from __future__ import annotations

import asyncio
from dataclasses import asdict
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update

from app.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.models.execution import TransformationExecution
from app.models.log import TransformationLog
from app.models.template import TargetTemplate
from app.services.detection.format_detector import FormatDetector
from app.services.schema.schema_discovery import SchemaDiscovery
from app.tasks.base import BaseTransformationTask
from app.utils.logger import get_logger

logger = get_logger(__name__)


@celery_app.task(bind=True, base=BaseTransformationTask, queue="default")
def detect_and_discover(self, execution_id: str, file_path: str):
    return asyncio.run(_detect_and_discover(execution_id, file_path, self.request.id))


async def _detect_and_discover(execution_id: str, file_path: str, task_id: str | None = None) -> dict:
    parsed_execution_id = UUID(str(execution_id))
    async with AsyncSessionLocal() as session:
        execution = (
            await session.execute(select(TransformationExecution).where(TransformationExecution.id == parsed_execution_id))
        ).scalar_one()
        await session.execute(
            update(TransformationExecution)
            .where(TransformationExecution.id == parsed_execution_id)
            .values(status="detecting", started_at=datetime.now(UTC), celery_task_id=task_id)
        )
        session.add(
            TransformationLog(
                execution_id=parsed_execution_id,
                correlation_id=execution.correlation_id,
                event="status_changed",
                details={"status": "detecting"},
                level="INFO",
            )
        )
        await session.commit()

    detection_result = FormatDetector().detect(file_path)
    schema_result = SchemaDiscovery().discover(file_path, detection_result)

    async with AsyncSessionLocal() as session:
        execution = (
            await session.execute(select(TransformationExecution).where(TransformationExecution.id == parsed_execution_id))
        ).scalar_one()
        session.add(
            TransformationLog(
                execution_id=parsed_execution_id,
                correlation_id=execution.correlation_id,
                event="format_detected",
                details=detection_result.to_dict(),
                level="INFO",
            )
        )
        session.add(
            TargetTemplate(
                integration_id=execution.integration_id,
                template_name=f"discovered_{execution.file_name or parsed_execution_id}",
                template_type="discovered",
                template_definition=schema_result.to_dict(),
                sample_file_path=file_path,
            )
        )
        await session.execute(
            update(TransformationExecution)
            .where(TransformationExecution.id == parsed_execution_id)
            .values(
                source_format=detection_result.format_type,
                status="detected",
                records_total=schema_result.total_rows,
            )
        )
        session.add(
            TransformationLog(
                execution_id=parsed_execution_id,
                correlation_id=execution.correlation_id,
                event="schema_discovered",
                details={"field_count": len(schema_result.fields), "total_rows": schema_result.total_rows},
                level="INFO",
            )
        )
        session.add(
            TransformationLog(
                execution_id=parsed_execution_id,
                correlation_id=execution.correlation_id,
                event="status_changed",
                details={"status": "detected", "source_format": detection_result.format_type},
                level="INFO",
            )
        )
        await session.commit()

    from app.tasks.mapping_tasks import run_ai_mapping

    run_ai_mapping.delay(
        execution_id=execution_id,
        integration_id=str(execution.integration_id) if execution.integration_id else None,
    )
    logger.info(
        "Detection and schema discovery completed",
        extra={"execution_id": execution_id, "format_type": detection_result.format_type},
    )
    return {"format_type": detection_result.format_type, "field_count": len(schema_result.fields)}
