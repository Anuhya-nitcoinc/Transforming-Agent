from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import update

from app.database import AsyncSessionLocal
from app.models.execution import TransformationExecution
from app.models.log import TransformationLog
from app.services.mapping.ai_mapper import AIMappingEngine, FieldMapping, MappingResult
from app.services.mapping.knowledge_base import MappingKnowledgeBase
from app.services.schema.schema_discovery import SchemaResult
from app.tasks.transform_tasks import run_transformation
from app.utils.logger import get_logger

logger = get_logger(__name__)


class MappingEngine:
    def __init__(self, knowledge_base: MappingKnowledgeBase | None = None, ai_mapper: AIMappingEngine | None = None) -> None:
        self.knowledge_base = knowledge_base or MappingKnowledgeBase()
        self.ai_mapper = ai_mapper or AIMappingEngine()

    async def run(
        self,
        execution_id: str,
        source_schema: SchemaResult,
        target_schema: SchemaResult,
        integration_id: str | None,
    ) -> MappingResult:
        result = await self.ai_mapper.map_fields(source_schema, target_schema, integration_id, execution_id)
        status = "manual_review" if result.manual_review_count else "mapped"
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(TransformationExecution)
                .where(TransformationExecution.id == UUID(str(execution_id)))
                .values(status=status, completed_at=None)
            )
            session.add(
                TransformationLog(
                    execution_id=UUID(str(execution_id)),
                    event="mapping_completed",
                    details=result.to_dict(),
                    level="INFO",
                )
            )
            await session.commit()

        if result.manual_review_count:
            logger.info("Mapping requires manual review", extra={"execution_id": execution_id})
        else:
            run_transformation.delay(execution_id=execution_id)
        return result
