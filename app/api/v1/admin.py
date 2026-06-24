from __future__ import annotations

import csv
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, delete, desc, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.execution import DeadLetterQueue, TransformationExecution
from app.models.integration import Integration
from app.models.log import TransformationLog
from app.models.mapping import MappingRepository
from app.models.template import TargetTemplate
from app.schemas.integration import IntegrationCreate, IntegrationRead

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/cleanup/placeholders")
async def cleanup_placeholders(session: AsyncSession = Depends(get_db)) -> dict:
    mapping_result = await session.execute(
        delete(MappingRepository).where(
            or_(
                MappingRepository.source_field.like("kb_source_%"),
                MappingRepository.target_field.like("kb_target_%"),
            )
        )
    )
    execution_result = await session.execute(
        delete(TransformationExecution).where(
            or_(TransformationExecution.file_name.is_(None), TransformationExecution.file_name == "")
        )
    )
    await session.commit()
    return {
        "deleted_mappings": mapping_result.rowcount or 0,
        "deleted_executions": execution_result.rowcount or 0,
    }


@router.get("/stats")
async def stats(session: AsyncSession = Depends(get_db)) -> dict:
    total = await _count(session, select(func.count()).select_from(TransformationExecution))
    today_count = int(
        (
            await session.execute(
                text(
                    """
                    SELECT COUNT(*)
                    FROM transformation_executions
                    WHERE created_at >= CURRENT_DATE AT TIME ZONE 'UTC'
                      AND created_at < (CURRENT_DATE + INTERVAL '1 day') AT TIME ZONE 'UTC'
                    """
                )
            )
        ).scalar()
        or 0
    )
    non_placeholder = and_(
        MappingRepository.source_field.not_like("kb_%"),
        MappingRepository.target_field.not_like("kb_%"),
    )
    mappings = await _count(session, select(func.count()).select_from(MappingRepository).where(non_placeholder))
    auto = await _count(
        session,
        select(func.count()).select_from(MappingRepository).where(non_placeholder, MappingRepository.auto_approved.is_(True)),
    )
    review = await _count(
        session,
        select(func.count())
        .select_from(MappingRepository)
        .where(non_placeholder, MappingRepository.approved.is_(False), MappingRepository.auto_approved.is_(False)),
    )
    await _normalize_dlq_resolved(session)
    dlq_result = await session.execute(text("SELECT COUNT(*) FROM dead_letter_queue WHERE resolved = false"))
    dlq = dlq_result.scalar() or 0
    return {"total_executions": total, "completed_today": today_count, "files_today": today_count, "auto_approval_rate": round(auto / mappings * 100, 2) if mappings else 0.0, "manual_review_count": review, "failed_count": 0, "avg_transform_seconds": 0, "dlq_count": dlq}


@router.get("/stats/daily")
async def daily(session: AsyncSession = Depends(get_db)) -> dict:
    rows = (
        await session.execute(
            text(
                """
                SELECT DATE(created_at AT TIME ZONE 'UTC') AS date, COUNT(*) AS count
                FROM transformation_executions
                WHERE created_at >= NOW() - INTERVAL '7 days'
                GROUP BY DATE(created_at AT TIME ZONE 'UTC')
                ORDER BY date ASC
                """
            )
        )
    ).all()
    return {"items": [{"date": str(day), "count": count} for day, count in rows]}


@router.get("/executions")
async def executions(status: str | None = None, limit: int = 50, offset: int = 0, session: AsyncSession = Depends(get_db)) -> dict:
    statement = select(TransformationExecution).order_by(desc(TransformationExecution.created_at)).limit(limit).offset(offset)
    if status:
        statement = statement.where(TransformationExecution.status == status)
    rows = (await session.execute(statement)).scalars().all()
    return {"items": [_execution(row) for row in rows], "limit": limit, "offset": offset}


@router.get("/executions/{execution_id}")
async def execution(execution_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    row = (await session.execute(select(TransformationExecution).where(TransformationExecution.id == UUID(str(execution_id))))).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Execution not found")
    return {"execution": _execution(row)}


@router.get("/executions/{execution_id}/logs")
async def logs(execution_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    rows = (await session.execute(select(TransformationLog).where(TransformationLog.execution_id == UUID(str(execution_id))).order_by(TransformationLog.timestamp))).scalars().all()
    return {"items": [{"event": row.event, "details": row.details, "timestamp": row.timestamp.isoformat()} for row in rows]}


@router.get("/integrations")
async def integrations(session: AsyncSession = Depends(get_db)) -> list[IntegrationRead]:
    return [IntegrationRead.model_validate(row) for row in (await session.execute(select(Integration))).scalars().all()]


@router.post("/integrations")
async def create_integration(payload: IntegrationCreate, session: AsyncSession = Depends(get_db)) -> IntegrationRead:
    row = Integration(**payload.model_dump())
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return IntegrationRead.model_validate(row)


@router.get("/review/queue")
async def review_queue(session: AsyncSession = Depends(get_db)) -> dict:
    rows = (
        await session.execute(
            select(MappingRepository)
            .where(MappingRepository.approved.is_(False))
            .where(MappingRepository.source_field.not_like("kb_%"))
            .where(MappingRepository.target_field.not_like("kb_%"))
        )
    ).scalars().all()
    return {"items": [{"id": str(row.id), "source_field": row.source_field, "target_field": row.target_field, "confidence": row.confidence_score} for row in rows]}


@router.get("/dlq")
async def dlq(session: AsyncSession = Depends(get_db)) -> dict:
    await _normalize_dlq_resolved(session)
    result = await session.execute(
        text(
            """
            SELECT
                d.id,
                d.execution_id,
                d.celery_task_id,
                d.failure_reason,
                d.retry_count,
                d.max_retries,
                d.next_retry_at,
                d.resolved,
                d.created_at,
                e.file_name,
                e.source_format
            FROM dead_letter_queue d
            LEFT JOIN transformation_executions e ON d.execution_id = e.id
            WHERE d.resolved = false
            ORDER BY d.created_at DESC
            """
        )
    )
    items = [dict(row) for row in result.mappings().all()]
    return {"items": items, "total": len(items)}


@router.get("/dlq/resolved")
async def dlq_resolved(session: AsyncSession = Depends(get_db)) -> dict:
    rows = (
        await session.execute(
            select(DeadLetterQueue).where(DeadLetterQueue.resolved.is_(True)).order_by(desc(DeadLetterQueue.resolved_at)).limit(50)
        )
    ).scalars().all()
    return {"items": [_dlq_row(row) for row in rows]}


@router.post("/dlq/{dlq_id}/retry")
async def retry_dlq(dlq_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    row = (await session.execute(select(DeadLetterQueue).where(DeadLetterQueue.id == UUID(str(dlq_id))))).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="DLQ item not found")
    if row.execution_id:
        from app.tasks.delivery_tasks import generate_and_deliver

        task = generate_and_deliver.delay(execution_id=str(row.execution_id), options={"retry_count": row.retry_count + 1})
        row.celery_task_id = task.id
    row.retry_count += 1
    row.next_retry_at = datetime.now(UTC)
    await session.commit()
    return {"success": True, "message": "Task requeued"}


@router.post("/dlq/{dlq_id}/resolve")
async def resolve_dlq(dlq_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    row = (await session.execute(select(DeadLetterQueue).where(DeadLetterQueue.id == UUID(str(dlq_id))))).scalar_one_or_none()
    if row:
        row.resolved = True
        row.resolved_at = datetime.now(UTC)
        await session.commit()
    return {"id": dlq_id, "resolved": True}


@router.get("/verify/{execution_id}")
async def verify_execution(execution_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    execution_row = (
        await session.execute(select(TransformationExecution).where(TransformationExecution.id == UUID(str(execution_id))))
    ).scalar_one_or_none()
    if execution_row is None:
        raise HTTPException(status_code=404, detail="Execution not found")
    output_path = Path(execution_row.output_file_path) if execution_row.output_file_path else None
    output_exists = bool(output_path and output_path.exists())
    target_fields = await _target_fields(session, execution_row)
    source_record_count = _count_source_records(execution_row)
    output_record_count = _count_output_records(output_path, execution_row.target_format) if output_path else execution_row.records_processed
    has_correct_target_fields = _has_correct_target_fields(output_path, target_fields) if output_exists else False
    records_match = source_record_count == output_record_count
    mappings_count = 0
    auto = 0
    manual = 0
    if execution_row.integration_id:
        mappings = (
            await session.execute(select(MappingRepository).where(MappingRepository.integration_id == execution_row.integration_id))
        ).scalars().all()
        mappings_count = len(mappings)
        auto = sum(1 for mapping in mappings if mapping.auto_approved)
        manual = sum(1 for mapping in mappings if mapping.approved and not mapping.auto_approved)
    elif target_fields:
        mappings_count = len(target_fields)
    checksum = ""
    if output_exists and output_path:
        checksum = hashlib.md5(output_path.read_bytes()).hexdigest()
    return {
        "execution_id": str(execution_row.id),
        "file_name": execution_row.file_name,
        "source_format": execution_row.source_format,
        "source_record_count": source_record_count,
        "target_format": execution_row.target_format,
        "output_record_count": output_record_count,
        "records_match": records_match,
        "output_file_exists": output_exists,
        "output_file_path": str(output_path) if output_path else None,
        "output_file_size_bytes": output_path.stat().st_size if output_exists and output_path else 0,
        "md5_checksum": checksum,
        "mappings_count": mappings_count,
        "auto_approved_count": auto,
        "manual_approved_count": manual,
        "has_correct_target_fields": has_correct_target_fields,
        "transformation_correct": output_exists and records_match and has_correct_target_fields,
    }


@router.delete("/executions/{execution_id}/reset")
async def reset_execution(execution_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    parsed_id = UUID(str(execution_id))
    execution_row = (
        await session.execute(select(TransformationExecution).where(TransformationExecution.id == parsed_id))
    ).scalar_one_or_none()
    if execution_row is None:
        raise HTTPException(status_code=404, detail="Execution not found")
    source_path = execution_row.file_path
    await session.execute(delete(TransformationLog).where(TransformationLog.execution_id == parsed_id))
    await session.execute(delete(DeadLetterQueue).where(DeadLetterQueue.execution_id == parsed_id))
    if source_path:
        await session.execute(
            delete(TargetTemplate).where(
                TargetTemplate.sample_file_path == source_path,
                TargetTemplate.template_type == "discovered",
            )
        )
    await session.execute(delete(TransformationExecution).where(TransformationExecution.id == parsed_id))
    await session.commit()
    output_dir = Path("output_files") / str(parsed_id)
    if output_dir.exists():
        shutil.rmtree(output_dir)
    return {"success": True, "execution_id": str(parsed_id), "message": "Execution reset"}


async def _target_fields(session: AsyncSession, execution_row: TransformationExecution) -> list[str]:
    target_template = None
    if execution_row.target_template_id:
        target_template = (
            await session.execute(select(TargetTemplate).where(TargetTemplate.id == execution_row.target_template_id).limit(1))
        ).scalar_one_or_none()
    if target_template is None:
        target_template = (
            await session.execute(select(TargetTemplate).where(TargetTemplate.template_name == "standard_output_csv").limit(1))
        ).scalar_one_or_none()
    if target_template is None:
        return []
    return [field.get("name", "") for field in target_template.template_definition.get("fields", []) if field.get("name")]


def _count_source_records(execution_row: TransformationExecution) -> int:
    source_path = Path(execution_row.file_path) if execution_row.file_path else None
    if not source_path or not source_path.exists():
        return execution_row.records_total
    if execution_row.source_format == "ptc_db":
        content = source_path.read_text(encoding="utf-8", errors="ignore")
        return len([record for record in content.split("#|") if record.strip()])
    if execution_row.source_format == "csv":
        with source_path.open(newline="", encoding="utf-8", errors="ignore") as handle:
            rows = list(csv.reader(handle))
        return max(len(rows) - 1, 0)
    if execution_row.source_format == "json":
        data = json.loads(source_path.read_text(encoding="utf-8"))
        return len(data) if isinstance(data, list) else 1
    if execution_row.source_format == "xml":
        root = ET.parse(source_path).getroot()
        return len(list(root))
    return execution_row.records_total


def _count_output_records(output_path: Path | None, target_format: str | None) -> int:
    if not output_path or not output_path.exists():
        return 0
    suffix = output_path.suffix.lower()
    if target_format == "csv" or suffix == ".csv":
        with output_path.open(newline="", encoding="utf-8", errors="ignore") as handle:
            rows = list(csv.reader(handle))
        return max(len(rows) - 1, 0)
    if target_format == "json" or suffix == ".json":
        data = json.loads(output_path.read_text(encoding="utf-8"))
        return len(data) if isinstance(data, list) else 1
    if target_format == "xml" or suffix == ".xml":
        root = ET.parse(output_path).getroot()
        return len(list(root))
    return 0


def _has_correct_target_fields(output_path: Path | None, target_fields: list[str]) -> bool:
    if not output_path or not output_path.exists() or not target_fields:
        return False
    suffix = output_path.suffix.lower()
    if suffix == ".csv":
        with output_path.open(newline="", encoding="utf-8", errors="ignore") as handle:
            header = next(csv.reader(handle), [])
        return header == target_fields
    if suffix == ".json":
        data = json.loads(output_path.read_text(encoding="utf-8"))
        first = data[0] if isinstance(data, list) and data else data
        return isinstance(first, dict) and list(first.keys()) == target_fields
    if suffix == ".xml":
        root = ET.parse(output_path).getroot()
        first = next(iter(root), None)
        return first is not None and [child.tag for child in first] == target_fields
    return False


async def _count(session: AsyncSession, statement) -> int:
    return int((await session.execute(statement)).scalar_one() or 0)


async def _normalize_dlq_resolved(session: AsyncSession) -> None:
    result = await session.execute(text("UPDATE dead_letter_queue SET resolved = false WHERE resolved IS NULL"))
    if (result.rowcount or 0) > 0:
        await session.commit()


def _execution(row: TransformationExecution) -> dict:
    return {"id": str(row.id), "file_name": row.file_name, "source_format": row.source_format, "target_format": row.target_format, "status": row.status, "records_processed": row.records_processed, "records_total": row.records_total, "duration_seconds": (row.completed_at - row.started_at).total_seconds() if row.started_at and row.completed_at else None}


def _dlq_row(row: DeadLetterQueue) -> dict:
    return {
        "id": str(row.id),
        "execution_id": str(row.execution_id) if row.execution_id else None,
        "failure_reason": row.failure_reason,
        "retry_count": row.retry_count,
        "max_retries": row.max_retries,
        "next_retry_at": row.next_retry_at.isoformat() if row.next_retry_at else None,
        "resolved": row.resolved,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }
