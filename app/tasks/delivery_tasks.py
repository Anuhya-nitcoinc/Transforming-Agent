from __future__ import annotations

import asyncio
import csv
import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import desc, select, update

from app.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.models.execution import TransformationExecution
from app.models.integration import Integration
from app.models.log import TransformationLog
from app.models.template import TargetTemplate
from app.services.cleanup.cleanup_service import CleanupService
from app.services.delivery.delivery_engine import DeliveryEngine
from app.services.output.output_generator import OutputGenerator
from app.services.schema.schema_discovery import FieldDefinition, SchemaResult
from app.tasks.base import BaseTransformationTask


@celery_app.task(bind=True, base=BaseTransformationTask, queue="default")
def generate_and_deliver(self, execution_id: str, options: dict | None = None):
    return asyncio.run(_generate_and_deliver(execution_id, options or {}))


@celery_app.task(bind=True, base=BaseTransformationTask, queue="default")
def cleanup_old_outputs(self):
    return asyncio.run(CleanupService().cleanup_old_outputs())


async def _generate_and_deliver(execution_id: str, options: dict) -> dict:
    try:
        await _set_status(execution_id, "delivering")
        execution, integration, schema, output_path = await _load_context(execution_id)
        records = _load_records(output_path)
        result = await OutputGenerator().generate(execution_id, records, "csv", schema, options)
        await _set_status(execution_id, "delivering", output_file_path=result.output_file_path, records_processed=result.records_written)
        delivery = await DeliveryEngine().deliver(execution_id, result.output_file_path, integration, options)
        if delivery.success:
            await CleanupService().cleanup_after_delivery(execution_id)
            await _set_status(execution_id, "completed", completed_at=datetime.now(UTC), output_file_path=result.output_file_path)
        return {"output": result.to_dict(), "delivery": asdict(delivery)}
    except Exception as exc:
        await _set_status(execution_id, "failed", error_message=str(exc), completed_at=datetime.now(UTC))
        raise


async def _set_status(execution_id: str, status: str, **values) -> None:
    parsed_id = UUID(str(execution_id))
    async with AsyncSessionLocal() as session:
        execution = (await session.execute(select(TransformationExecution).where(TransformationExecution.id == parsed_id))).scalar_one()
        await session.execute(update(TransformationExecution).where(TransformationExecution.id == parsed_id).values(status=status, **values))
        session.add(
            TransformationLog(
                execution_id=parsed_id,
                correlation_id=execution.correlation_id,
                event="status_changed",
                details={"status": status, **{key: str(value) for key, value in values.items()}},
                level="INFO" if status != "failed" else "ERROR",
            )
        )
        await session.commit()


async def _load_context(execution_id: str):
    async with AsyncSessionLocal() as session:
        execution = (await session.execute(select(TransformationExecution).where(TransformationExecution.id == UUID(str(execution_id))))).scalar_one()
        integration = None
        if execution.integration_id:
            integration = (await session.execute(select(Integration).where(Integration.id == execution.integration_id))).scalar_one_or_none()
        if integration is None:
            integration = Integration(integration_name="default", destination_path="output_files", output_format="csv")
        template = (
            await session.execute(
                select(TargetTemplate)
                .where(TargetTemplate.template_name == "standard_output_csv")
                .where(TargetTemplate.template_type == "schema_definition")
                .order_by(desc(TargetTemplate.created_at))
                .limit(1)
            )
        ).scalar_one()
        log = (
            await session.execute(
                select(TransformationLog)
                .where(TransformationLog.execution_id == UUID(str(execution_id)))
                .where(TransformationLog.event == "transformation_completed")
                .order_by(desc(TransformationLog.timestamp))
                .limit(1)
            )
        ).scalar_one()
    return execution, integration, _schema_from_dict(template.template_definition), log.details["output_file_path"]


def _load_records(path: str) -> list[dict]:
    file_path = Path(path)
    if file_path.suffix.lower() == ".json":
        payload = json.loads(file_path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, list) else [payload]
    with file_path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _schema_from_dict(payload: dict) -> SchemaResult:
    return SchemaResult(
        fields=[
            FieldDefinition(
                name=field["name"],
                data_type=field.get("data_type") or field.get("type", "string"),
                position=field["position"],
                nullable=not field.get("required", False),
                sample_values=field.get("sample_values", []),
                is_empty_ratio=field.get("is_empty_ratio", 0.0),
            )
            for field in payload["fields"]
        ],
        sample_rows=[],
        total_rows=0,
        source_format="csv",
        raw_schema=payload,
    )
