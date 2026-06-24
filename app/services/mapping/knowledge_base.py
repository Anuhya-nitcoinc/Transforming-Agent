from __future__ import annotations

from uuid import UUID

from sqlalchemy import select, update

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.mapping import MappingRepository
from app.services.mapping.ai_mapper import FieldMapping


class MappingKnowledgeBase:
    async def find_existing_mapping(
        self,
        integration_id: str | None,
        source_field: str,
        target_field: str,
    ) -> FieldMapping | None:
        async with AsyncSessionLocal() as session:
            statement = (
                select(MappingRepository)
                .where(MappingRepository.integration_id == self._uuid_or_none(integration_id))
                .where(MappingRepository.source_field == source_field)
                .where(MappingRepository.target_field == target_field)
                .where(MappingRepository.approved.is_(True))
                .limit(1)
            )
            row = (await session.execute(statement)).scalar_one_or_none()
        return self._to_field_mapping(row) if row else None

    async def save_mappings(self, integration_id: str | None, mappings: list[FieldMapping]) -> None:
        async with AsyncSessionLocal() as session:
            for mapping in mappings:
                auto_approved = mapping.confidence >= settings.confidence_threshold
                session.add(
                    MappingRepository(
                        integration_id=self._uuid_or_none(integration_id),
                        source_field=mapping.source_field or "",
                        target_field=mapping.target_field,
                        transformation_rule=mapping.transformation_rule,
                        confidence_score=mapping.confidence,
                        auto_approved=auto_approved,
                        approved=auto_approved,
                    )
                )
            await session.commit()

    async def get_all_approved_mappings(self, integration_id: str | None) -> list[dict]:
        async with AsyncSessionLocal() as session:
            rows = (
                await session.execute(
                    select(MappingRepository)
                    .where(MappingRepository.integration_id == self._uuid_or_none(integration_id))
                    .where(MappingRepository.approved.is_(True))
                )
            ).scalars()
            return [self._row_to_dict(row) for row in rows]

    async def approve_mapping(self, mapping_id: str, approved_by: str) -> None:
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(MappingRepository)
                .where(MappingRepository.id == UUID(str(mapping_id)))
                .values(approved=True, approved_by=approved_by)
            )
            await session.commit()

    async def get_manual_review_queue(self, integration_id: str | None) -> list[dict]:
        async with AsyncSessionLocal() as session:
            rows = (
                await session.execute(
                    select(MappingRepository)
                    .where(MappingRepository.integration_id == self._uuid_or_none(integration_id))
                    .where(MappingRepository.approved.is_(False))
                    .where(MappingRepository.auto_approved.is_(False))
                )
            ).scalars()
            return [self._row_to_dict(row) for row in rows]

    def _to_field_mapping(self, row: MappingRepository) -> FieldMapping:
        confidence = float(row.confidence_score or 0.0)
        return FieldMapping(
            source_field=row.source_field or None,
            target_field=row.target_field,
            confidence=confidence,
            transformation_rule=row.transformation_rule or {"type": "direct"},
            reasoning="reused approved mapping",
            auto_approved=confidence >= settings.confidence_threshold,
        )

    def _row_to_dict(self, row: MappingRepository) -> dict:
        return {
            "id": str(row.id),
            "integration_id": str(row.integration_id) if row.integration_id else None,
            "source_field": row.source_field or None,
            "target_field": row.target_field,
            "transformation_rule": row.transformation_rule,
            "confidence": row.confidence_score,
            "approved": row.approved,
            "approved_by": row.approved_by,
            "auto_approved": row.auto_approved,
        }

    def _uuid_or_none(self, value: str | None) -> UUID | None:
        return UUID(str(value)) if value else None
