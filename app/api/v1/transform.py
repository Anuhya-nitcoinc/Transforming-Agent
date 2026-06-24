from __future__ import annotations

from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.execution import TransformationExecution
from app.models.log import TransformationLog
from app.tasks.transform_tasks import run_transformation

router = APIRouter(prefix="/transform", tags=["transform"])


class TransformRunRequest(BaseModel):
    execution_id: str
    target_format: str = "json"
    output_delimiter: str | None = None


@router.post("/run")
async def run_transform(request: TransformRunRequest) -> dict:
    options = {"output_delimiter": request.output_delimiter} if request.output_delimiter else {}
    task = run_transformation.delay(
        execution_id=request.execution_id,
        target_format=request.target_format,
        options=options,
    )
    return {"task_id": task.id, "execution_id": request.execution_id, "status": "transformation_queued"}


@router.get("/{execution_id}")
async def get_transform(execution_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    execution = (
        await session.execute(select(TransformationExecution).where(TransformationExecution.id == UUID(str(execution_id))))
    ).scalar_one_or_none()
    if execution is None:
        raise HTTPException(status_code=404, detail="Execution not found")
    log = await _latest_transform_log(session, execution_id)
    details = log.details if log else {}
    return {
        "execution_id": execution_id,
        "status": execution.status,
        "records_processed": execution.records_processed,
        "records_failed": execution.records_failed,
        "output_file_path": details.get("output_file_path"),
    }


@router.get("/{execution_id}/download")
async def download_transform(execution_id: str, session: AsyncSession = Depends(get_db)):
    log = await _latest_transform_log(session, execution_id)
    output_file_path = (log.details or {}).get("output_file_path") if log else None
    if not output_file_path or not Path(output_file_path).exists():
        raise HTTPException(status_code=404, detail="Output file not found")
    return FileResponse(output_file_path, filename=Path(output_file_path).name)


async def _latest_transform_log(session: AsyncSession, execution_id: str) -> TransformationLog | None:
    return (
        await session.execute(
            select(TransformationLog)
            .where(TransformationLog.execution_id == UUID(str(execution_id)))
            .where(TransformationLog.event.in_(["transformation_completed", "transformation_failed"]))
            .order_by(desc(TransformationLog.timestamp))
            .limit(1)
        )
    ).scalar_one_or_none()
