from __future__ import annotations

from pathlib import Path
import tempfile
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.execution import TransformationExecution
from app.models.template import TargetTemplate
from app.services.detection.format_detector import FormatDetector

router = APIRouter(prefix="/detect", tags=["detection"])


class DetectRequest(BaseModel):
    file_path: str


@router.post("")
async def detect_file(request: DetectRequest) -> dict:
    if not Path(request.file_path).exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FormatDetector().detect(request.file_path).to_dict()


@router.post("-preview")
async def detect_preview(file: UploadFile = File(...)) -> dict:
    suffix = Path(file.filename or "").suffix
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_file.write(await file.read(8192))
            temp_path = temp_file.name
        return FormatDetector().detect(temp_path).to_dict()
    finally:
        if temp_path and Path(temp_path).exists():
            Path(temp_path).unlink()


@router.get("/{execution_id}")
async def get_detection_status(execution_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    parsed_execution_id = UUID(execution_id)
    execution = (
        await session.execute(select(TransformationExecution).where(TransformationExecution.id == parsed_execution_id))
    ).scalar_one_or_none()
    if execution is None:
        raise HTTPException(status_code=404, detail="Execution not found")

    template = (
        await session.execute(
            select(TargetTemplate)
            .where(TargetTemplate.sample_file_path == execution.file_path)
            .where(TargetTemplate.template_type == "discovered")
            .order_by(desc(TargetTemplate.created_at))
            .limit(1)
        )
    ).scalar_one_or_none()
    return {
        "execution_id": str(execution.id),
        "status": execution.status,
        "format_type": execution.source_format,
        "file_name": execution.file_name,
        "schema": template.template_definition if template else None,
    }
