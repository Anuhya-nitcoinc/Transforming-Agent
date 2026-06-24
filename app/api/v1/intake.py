from __future__ import annotations

from pathlib import Path

import aiofiles
from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import settings
from app.services.intake.intake_agent import IntakeAgent
from app.utils.logger import get_correlation_id

router = APIRouter(prefix="/intake", tags=["intake"])


@router.post("/upload")
async def upload_file(
    file: UploadFile = File(...),
    integration_id: str | None = Form(default=None),
    target_template_id: str | None = Form(default=None),
) -> dict:
    intake_folder = Path(settings.intake_folder)
    intake_folder.mkdir(parents=True, exist_ok=True)
    target_path = intake_folder / Path(file.filename or "uploaded_file").name
    max_bytes = settings.max_file_size_mb * 1024 * 1024
    written = 0
    async with aiofiles.open(target_path, "wb") as output:
        while chunk := await file.read(1024 * 1024):
            written += len(chunk)
            if written > max_bytes:
                raise HTTPException(status_code=413, detail="File exceeds MAX_FILE_SIZE_MB")
            await output.write(chunk)

    execution_id = await IntakeAgent().process_new_file(str(target_path), integration_id, target_template_id)
    return {
        "execution_id": execution_id,
        "file_name": target_path.name,
        "status": "pending",
        "correlation_id": get_correlation_id(),
    }
