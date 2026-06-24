from __future__ import annotations

import csv
import os
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.execution import TransformationExecution

router = APIRouter(prefix="/output", tags=["output"])


@router.get("/{execution_id}/download")
async def download(execution_id: str, session: AsyncSession = Depends(get_db)):
    execution = await _execution(session, execution_id)
    if not execution.output_file_path:
        raise HTTPException(status_code=404, detail="Output file not yet generated")
    output_path = execution.output_file_path
    if not os.path.exists(output_path):
        raise HTTPException(
            status_code=404,
            detail="Output file not found on disk. Possible causes: transformation not complete, file was cleaned up",
        )
    extension = os.path.splitext(output_path)[1].lower()
    content_type_map = {
        ".csv": "text/csv",
        ".json": "application/json",
        ".xml": "application/xml",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    source_name = os.path.splitext(execution.file_name or "output")[0]
    download_filename = f"{source_name}_output{extension or '.dat'}"
    return FileResponse(
        path=output_path,
        filename=download_filename,
        media_type=content_type_map.get(extension, "application/octet-stream"),
        headers={"Content-Disposition": f'attachment; filename="{download_filename}"'},
    )


@router.get("/{execution_id}/preview")
async def preview(execution_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    execution = await _execution(session, execution_id)
    if not execution.output_file_path:
        return {"records": [], "message": "not ready"}
    path = Path(execution.output_file_path)
    if not path.exists():
        return {"records": [], "message": "not found"}
    with path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        records = []
        for index, row in enumerate(reader):
            if index >= 10:
                break
            records.append(row)
    return {"records": records, "total_available": execution.records_processed}


async def _execution(session: AsyncSession, execution_id: str) -> TransformationExecution:
    execution = (
        await session.execute(select(TransformationExecution).where(TransformationExecution.id == UUID(str(execution_id))))
    ).scalar_one_or_none()
    if execution is None:
        raise HTTPException(status_code=404, detail="Execution not found")
    return execution
