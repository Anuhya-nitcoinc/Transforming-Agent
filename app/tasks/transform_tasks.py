from __future__ import annotations

import asyncio
from uuid import UUID

from sqlalchemy import desc, select, update

from app.celery_app import celery_app
from app.config import settings
from app.database import AsyncSessionLocal
from app.models.execution import TransformationExecution
from app.models.mapping import MappingRepository
from app.models.log import TransformationLog
from app.models.template import TargetTemplate
from app.services.mapping.ai_mapper import FieldMapping
from app.services.schema.schema_discovery import FieldDefinition, SchemaResult
from app.services.transformation.transformation_engine import TransformationEngine
from app.tasks.base import BaseTransformationTask
from app.utils.logger import get_logger

logger = get_logger(__name__)


@celery_app.task(bind=True, base=BaseTransformationTask, queue="default")
def run_transformation(self, execution_id: str, target_format: str | None = None, options: dict | None = None):
    return asyncio.run(_run_transformation(execution_id, target_format, options or {}))


async def _run_transformation(execution_id: str, target_format: str | None = None, options: dict | None = None) -> dict:
    await _set_status(execution_id, "transforming")
    execution, source_schema, target_schema, mappings = await _load_transform_context(execution_id)
    result = await TransformationEngine().transform(
        execution_id=execution_id,
        source_file_path=execution.file_path,
        source_format=execution.source_format or source_schema.source_format,
        target_format=target_format or execution.target_format or "csv",
        mappings=mappings,
        source_schema=source_schema,
        target_schema=target_schema,
        output_folder=settings.output_folder,
        options=options or {},
    )
    await _record_transform_result(execution_id, result)
    logger.info(
        "Transformation complete: %s records written",
        result.records_processed,
        extra={"execution_id": execution_id, "records": result.records_processed},
    )
    if result.success:
        from app.tasks.delivery_tasks import generate_and_deliver

        generate_and_deliver.delay(execution_id=execution_id, options=options or {})
    return result.to_dict()


async def _set_status(execution_id: str, status: str, **values) -> None:
    parsed_id = UUID(str(execution_id))
    async with AsyncSessionLocal() as session:
        execution = (await session.execute(select(TransformationExecution).where(TransformationExecution.id == parsed_id))).scalar_one()
        await session.execute(
            update(TransformationExecution)
            .where(TransformationExecution.id == parsed_id)
            .values(status=status, **values)
        )
        session.add(
            TransformationLog(
                execution_id=parsed_id,
                correlation_id=execution.correlation_id,
                event="status_changed",
                details={"status": status, **values},
                level="INFO",
            )
        )
        await session.commit()


async def _record_transform_result(execution_id: str, result) -> None:
    parsed_id = UUID(str(execution_id))
    async with AsyncSessionLocal() as session:
        execution = (await session.execute(select(TransformationExecution).where(TransformationExecution.id == parsed_id))).scalar_one()
        status = "transformed" if result.success else "failed"
        values = {
            "status": status,
            "records_processed": result.records_processed,
            "records_failed": result.records_failed,
            "output_file_path": result.output_file_path,
            "error_message": None if result.success else "; ".join(result.errors),
        }
        await session.execute(update(TransformationExecution).where(TransformationExecution.id == parsed_id).values(**values))
        session.add(
            TransformationLog(
                execution_id=parsed_id,
                correlation_id=execution.correlation_id,
                event="status_changed",
                details=values,
                level="INFO" if result.success else "ERROR",
            )
        )
        await session.commit()


async def _load_transform_context(
    execution_id: str,
) -> tuple[TransformationExecution, SchemaResult, SchemaResult, list[FieldMapping]]:
    async with AsyncSessionLocal() as session:
        execution = (
            await session.execute(select(TransformationExecution).where(TransformationExecution.id == UUID(str(execution_id))))
        ).scalar_one()
        source_template = (
            await session.execute(
                select(TargetTemplate)
                .where(TargetTemplate.sample_file_path == execution.file_path)
                .where(TargetTemplate.template_type == "discovered")
                .order_by(desc(TargetTemplate.created_at))
                .limit(1)
            )
        ).scalar_one()
        target_template = (
            await session.execute(
                select(TargetTemplate)
                .where((TargetTemplate.integration_id == execution.integration_id) | (TargetTemplate.template_name == "standard_output_csv"))
                .where(TargetTemplate.template_type.in_(["sample_file", "schema_definition"]))
                .order_by(desc(TargetTemplate.created_at))
                .limit(1)
            )
        ).scalar_one_or_none()
        mapping_rows = (
            await session.execute(
                select(MappingRepository)
                .where(MappingRepository.integration_id == execution.integration_id)
                .where(MappingRepository.approved.is_(True))
            )
        ).scalars()
        mappings = [
            FieldMapping(
                source_field=row.source_field or None,
                target_field=row.target_field,
                confidence=float(row.confidence_score or 0.0),
                transformation_rule=row.transformation_rule or {"type": "direct"},
                reasoning="approved mapping",
                auto_approved=row.auto_approved,
            )
            for row in mapping_rows
        ]
    source_schema = _schema_from_dict(source_template.template_definition)
    target_schema = _schema_from_dict(target_template.template_definition) if target_template else source_schema
    return execution, source_schema, target_schema, mappings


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
        source_format=payload.get("source_format", "unknown"),
        raw_schema=payload.get("raw_schema", {}),
    )
