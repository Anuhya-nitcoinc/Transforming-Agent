from __future__ import annotations

import asyncio
import json
import re
from dataclasses import asdict, dataclass
from typing import Any

import httpx

from app.config import settings
from app.services.mapping.prompt_builder import PromptBuilder
from app.services.schema.schema_discovery import SchemaResult
from app.utils.logger import get_logger

logger = get_logger(__name__)


class MappingError(RuntimeError):
    pass


@dataclass(slots=True)
class FieldMapping:
    source_field: str | None
    target_field: str
    confidence: float
    transformation_rule: dict
    reasoning: str
    auto_approved: bool

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class MappingResult:
    mappings: list[FieldMapping]
    overall_confidence: float
    auto_approved_count: int
    manual_review_count: int
    unmapped_source_fields: list[str]
    tokens_used: int

    def to_dict(self) -> dict:
        return {
            "mappings": [mapping.to_dict() for mapping in self.mappings],
            "overall_confidence": self.overall_confidence,
            "auto_approved_count": self.auto_approved_count,
            "manual_review_count": self.manual_review_count,
            "unmapped_source_fields": self.unmapped_source_fields,
            "tokens_used": self.tokens_used,
        }


class AIMappingEngine:
    def __init__(self, prompt_builder: PromptBuilder | None = None) -> None:
        self.prompt_builder = prompt_builder or PromptBuilder()

    async def map_fields(
        self,
        source_schema: SchemaResult,
        target_schema: SchemaResult,
        integration_id: str | None,
        execution_id: str,
    ) -> MappingResult:
        from app.services.mapping.knowledge_base import MappingKnowledgeBase

        knowledge_base = MappingKnowledgeBase()
        existing = await knowledge_base.get_all_approved_mappings(integration_id)
        target_fields = target_schema.raw_schema.get("fields") or target_schema.fields
        prompt = self.prompt_builder.build_mapping_prompt(
            source_schema.fields,
            target_fields,
            source_schema.source_format,
            target_schema.source_format,
            existing,
        )
        payload, tokens_used = await self._call_provider_with_retry(prompt)
        result = self._parse_mapping_payload(payload)
        await knowledge_base.save_mappings(integration_id, result.mappings)
        logger.info(
            "AI mapping completed",
            extra={
                "execution_id": execution_id,
                "overall_confidence": result.overall_confidence,
                "auto_approved_count": result.auto_approved_count,
                "manual_review_count": result.manual_review_count,
                "tokens_used": tokens_used,
            },
        )
        return MappingResult(
            mappings=result.mappings,
            overall_confidence=result.overall_confidence,
            auto_approved_count=result.auto_approved_count,
            manual_review_count=result.manual_review_count,
            unmapped_source_fields=result.unmapped_source_fields,
            tokens_used=tokens_used,
        )

    def _parse_mapping_payload(self, raw_response: str) -> MappingResult:
        cleaned = self._strip_markdown_fences(raw_response)
        try:
            payload = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            logger.error("AI mapping JSON parse failed", extra={"raw_response": raw_response})
            raise MappingError("AI mapper returned invalid JSON") from exc

        mappings: list[FieldMapping] = []
        for item in payload.get("mappings", []):
            confidence = float(item.get("confidence") or 0.0)
            mappings.append(
                FieldMapping(
                    source_field=item.get("source_field"),
                    target_field=str(item.get("target_field")),
                    confidence=confidence,
                    transformation_rule=item.get("transformation_rule") or {"type": "direct"},
                    reasoning=item.get("reasoning") or "",
                    auto_approved=confidence >= settings.confidence_threshold,
                )
            )
        auto_count = sum(1 for mapping in mappings if mapping.auto_approved)
        return MappingResult(
            mappings=mappings,
            overall_confidence=float(payload.get("overall_confidence") or 0.0),
            auto_approved_count=auto_count,
            manual_review_count=len(mappings) - auto_count,
            unmapped_source_fields=payload.get("unmapped_source_fields") or [],
            tokens_used=0,
        )

    def _strip_markdown_fences(self, raw_response: str) -> str:
        text = raw_response.strip()
        match = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL | re.IGNORECASE)
        return match.group(1).strip() if match else text

    async def _call_provider_with_retry(self, prompt: str) -> tuple[str, int]:
        try:
            return await self._call_with_one_retry(self._call_anthropic, prompt)
        except Exception as anthropic_error:
            logger.warning("Anthropic mapping call failed, trying Cohere fallback", extra={"error": str(anthropic_error)})
            try:
                return await self._call_with_one_retry(self._call_cohere, prompt)
            except Exception as cohere_error:
                raise MappingError(f"AI providers failed: {cohere_error}") from cohere_error

    async def _call_with_one_retry(self, call, prompt: str) -> tuple[str, int]:
        try:
            return await call(prompt)
        except Exception:
            await asyncio.sleep(5)
            return await call(prompt)

    async def _call_anthropic(self, prompt: str) -> tuple[str, int]:
        if not settings.anthropic_api_key:
            raise MappingError("ANTHROPIC_API_KEY is not configured")
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": settings.anthropic_api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": settings.claude_model,
                    "max_tokens": settings.claude_max_tokens,
                    "messages": [{"role": "user", "content": prompt}],
                },
            )
            if response.status_code in {429, 500, 502, 503, 504}:
                raise MappingError(f"Anthropic transient failure: {response.status_code}")
            response.raise_for_status()
            data = response.json()
        text = "".join(part.get("text", "") for part in data.get("content", []) if part.get("type") == "text")
        usage = data.get("usage", {})
        return text, int(usage.get("input_tokens", 0) or 0) + int(usage.get("output_tokens", 0) or 0)

    async def _call_cohere(self, prompt: str) -> tuple[str, int]:
        if not settings.cohere_api_key:
            raise MappingError("COHERE_API_KEY is not configured")
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                "https://api.cohere.com/v2/chat",
                headers={"Authorization": f"Bearer {settings.cohere_api_key}", "content-type": "application/json"},
                json={
                    "model": settings.cohere_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "max_tokens": settings.claude_max_tokens,
                },
            )
            if response.status_code in {429, 500, 502, 503, 504}:
                raise MappingError(f"Cohere transient failure: {response.status_code}")
            response.raise_for_status()
            data = response.json()
        message = data.get("message", {})
        content = message.get("content", [])
        text = "".join(part.get("text", "") for part in content if isinstance(part, dict))
        billed_units = data.get("usage", {}).get("billed_units", {})
        tokens = int(billed_units.get("input_tokens", 0) or 0) + int(billed_units.get("output_tokens", 0) or 0)
        return text, tokens
