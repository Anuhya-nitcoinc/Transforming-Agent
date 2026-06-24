from __future__ import annotations

import asyncio
from uuid import UUID

from sqlalchemy import desc, select, update

from app.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.models.execution import TransformationExecution
from app.models.log import TransformationLog
from app.models.template import TargetTemplate
from app.services.mapping.mapping_engine import MappingEngine
from app.services.schema.schema_discovery import FieldDefinition, SchemaResult
from app.tasks.base import BaseTransformationTask
from app.utils.logger import get_logger

logger = get_logger(__name__)

class TargetSchemaNotConfiguredError(RuntimeError):
    pass


@celery_app.task(bind=True, base=BaseTransformationTask, queue="default")
def run_ai_mapping(self, execution_id: str, integration_id: str | None = None):
    return asyncio.run(_run_ai_mapping(execution_id, integration_id))


async def _run_ai_mapping(execution_id: str, integration_id: str | None = None) -> dict:
    await _set_status(execution_id, "mapping")
    try:
        source_schema, target_schema, resolved_integration_id = await _load_schemas(execution_id, integration_id)
    except TargetSchemaNotConfiguredError as exc:
        return {"success": False, "error": str(exc)}
    logger.info(
        "Mapping %s (%s fields) -> %s (%s fields)",
        source_schema.source_format,
        len(source_schema.fields),
        target_schema.raw_schema.get("schema_name", target_schema.source_format),
        len(target_schema.fields),
        extra={"execution_id": execution_id},
    )
    logger.info("Calling Claude API...", extra={"execution_id": execution_id})
    result = await MappingEngine().run(execution_id, source_schema, target_schema, resolved_integration_id)
    logger.info(
        "Received %s mappings, overall confidence: %.2f",
        len(result.mappings),
        result.overall_confidence,
        extra={"execution_id": execution_id},
    )
    await _set_status(execution_id, "manual_review" if result.manual_review_count else "mapped")
    return result.to_dict()


async def _set_status(execution_id: str, status: str) -> None:
    parsed_id = UUID(str(execution_id))
    async with AsyncSessionLocal() as session:
        execution = (await session.execute(select(TransformationExecution).where(TransformationExecution.id == parsed_id))).scalar_one()
        await session.execute(update(TransformationExecution).where(TransformationExecution.id == parsed_id).values(status=status))
        session.add(
            TransformationLog(
                execution_id=parsed_id,
                correlation_id=execution.correlation_id,
                event="status_changed",
                details={"status": status},
                level="INFO",
            )
        )
        await session.commit()


async def _load_schemas(execution_id: str, integration_id: str | None = None) -> tuple[SchemaResult, SchemaResult, str | None]:
    async with AsyncSessionLocal() as session:
        execution = (
            await session.execute(select(TransformationExecution).where(TransformationExecution.id == UUID(str(execution_id))))
        ).scalar_one()
        resolved_integration_id = integration_id or (str(execution.integration_id) if execution.integration_id else None)
        source_template = (
            await session.execute(
                select(TargetTemplate)
                .where(TargetTemplate.sample_file_path == execution.file_path)
                .where(TargetTemplate.template_type == "discovered")
                .order_by(desc(TargetTemplate.created_at))
                .limit(1)
            )
        ).scalar_one_or_none()
        if source_template is None:
            await _fail_mapping(session, execution, "Source schema not found")
            raise TargetSchemaNotConfiguredError("Source schema not found")

        target_template = (
            await session.execute(select(TargetTemplate).where(TargetTemplate.id == execution.target_template_id).limit(1))
        ).scalar_one_or_none() if execution.target_template_id else None
        if target_template is None:
            source_format = source_template.template_definition.get("source_format", "unknown")
            format_to_schema = {
                "ptc_db": "wms_notification_csv",
                "xml": "shipment_summary_csv",
                "edi": "freight_load_csv",
                "csv": None,
                "json": None,
                "xlsx": None,
            }
            schema_name = format_to_schema.get(source_format)
            if schema_name:
                target_template = (
                    await session.execute(
                        select(TargetTemplate)
                        .where(TargetTemplate.template_definition["schema_name"].astext == schema_name)
                        .where(TargetTemplate.template_type == "system_target")
                        .limit(1)
                    )
                ).scalar_one_or_none()
        if target_template is None:
            source_format = source_template.template_definition.get("source_format", "unknown")
            message = (
                f"No target schema found for source format: {source_format}. "
                "Please configure a target schema for this integration."
            )
            await _fail_mapping(session, execution, message)
            logger.error(
                "No target schema for execution %s, source_format: %s",
                execution_id,
                source_format,
            )
            raise TargetSchemaNotConfiguredError(message)
    source_schema = _schema_from_dict(source_template.template_definition)
    target_schema = _schema_from_dict(target_template.template_definition)
    return source_schema, target_schema, resolved_integration_id


async def _fail_mapping(session, execution: TransformationExecution, message: str) -> None:
    await session.execute(
        update(TransformationExecution)
        .where(TransformationExecution.id == execution.id)
        .values(status="failed", error_message=message)
    )
    session.add(
        TransformationLog(
            execution_id=execution.id,
            correlation_id=execution.correlation_id,
            event="mapping_failed",
            details={"error": message},
            level="ERROR",
        )
    )
    await session.commit()


def _schema_from_dict(payload: dict) -> SchemaResult:
    return SchemaResult(
        fields=[
            FieldDefinition(
                name=field["name"],
                data_type=field.get("data_type") or field.get("type", "string"),
                position=field.get("position", index),
                nullable=not field.get("required", not field.get("nullable", True)),
                sample_values=field.get("sample_values", []),
                is_empty_ratio=field.get("is_empty_ratio", 0.0),
            )
            for index, field in enumerate(payload.get("fields", []))
        ],
        sample_rows=payload.get("sample_rows", []),
        total_rows=int(payload.get("total_rows", 0) or 0),
        source_format=payload.get("source_format") or payload.get("format", "unknown"),
        raw_schema=payload,
    )
