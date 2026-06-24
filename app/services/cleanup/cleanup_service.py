from __future__ import annotations

import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.execution import TransformationExecution


class CleanupService:
    async def cleanup_after_delivery(self, execution_id: str) -> None:
        async with AsyncSessionLocal() as session:
            execution = (
                await session.execute(select(TransformationExecution).where(TransformationExecution.id == UUID(str(execution_id))))
            ).scalar_one_or_none()
        if execution and execution.file_name:
            intake_path = Path(settings.intake_folder) / execution.file_name
            if intake_path.exists():
                intake_path.unlink()

    async def reject_unsupported_file(self, file_path: str, reason: str) -> str:
        source = Path(file_path)
        rejected_dir = Path(settings.intake_folder) / "rejected"
        rejected_dir.mkdir(parents=True, exist_ok=True)
        target = rejected_dir / source.name
        shutil.move(str(source), target)
        target.with_suffix(target.suffix + ".rejected.txt").write_text(reason, encoding="utf-8")
        return str(target)

    async def cleanup_old_outputs(self) -> int:
        cutoff = datetime.now(UTC) - timedelta(days=settings.file_retention_days)
        removed = 0
        for path in Path(settings.output_folder).iterdir():
            if path.is_dir() and datetime.fromtimestamp(path.stat().st_mtime, UTC) < cutoff:
                shutil.rmtree(path)
                removed += 1
        return removed
