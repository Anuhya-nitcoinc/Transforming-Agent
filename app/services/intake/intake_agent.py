from __future__ import annotations

import hashlib
from pathlib import Path
from uuid import UUID

import aiofiles
from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.execution import TransformationExecution
from app.models.log import TransformationLog
from app.tasks.detection_tasks import detect_and_discover
from app.utils.logger import get_correlation_id, get_logger, set_correlation_id

logger = get_logger(__name__)

ACTIVE_STATUSES = {"pending", "detecting", "detected", "mapping", "mapped", "transforming", "delivering"}


class IntakeAgent:
    async def process_new_file(
        self,
        file_path: str,
        integration_id: str | None = None,
        target_template_id: str | None = None,
    ) -> str:
        correlation_id = set_correlation_id()
        checksum = await self._md5(file_path)
        path = Path(file_path)
        async with AsyncSessionLocal() as session:
            duplicate = await self._find_duplicate(session, checksum)
            if duplicate and duplicate.status in ACTIVE_STATUSES:
                logger.info(
                    "Duplicate file skipped - already processing",
                    extra={"file_path": file_path, "checksum": checksum, "execution_id": str(duplicate.id)},
                )
                return str(duplicate.id)
            if duplicate:
                logger.info(
                    "Same file re-uploaded; creating new execution",
                    extra={"file_path": file_path, "checksum": checksum, "previous_status": duplicate.status},
                )

            execution = TransformationExecution(
                integration_id=UUID(integration_id) if integration_id else None,
                file_name=path.name,
                file_path=str(path),
                file_checksum=checksum,
                target_template_id=UUID(target_template_id) if target_template_id else None,
                status="pending",
                correlation_id=UUID(correlation_id),
            )
            session.add(execution)
            await session.flush()
            session.add(
                TransformationLog(
                    execution_id=execution.id,
                    correlation_id=UUID(correlation_id),
                    event="file_received",
                    details={"file_path": str(path), "file_name": path.name, "checksum": checksum},
                    level="INFO",
                )
            )
            await session.commit()

            task = detect_and_discover.delay(execution_id=str(execution.id), file_path=str(path))
            execution.celery_task_id = task.id
            await session.commit()

        logger.info(
            "File intake queued detection",
            extra={"file_path": file_path, "execution_id": str(execution.id), "correlation_id": get_correlation_id()},
        )
        return str(execution.id)

    async def _md5(self, file_path: str) -> str:
        digest = hashlib.md5()
        async with aiofiles.open(file_path, "rb") as file:
            while chunk := await file.read(1024 * 1024):
                digest.update(chunk)
        return digest.hexdigest()

    async def _find_duplicate(self, session, checksum: str):
        statement = (
            select(TransformationExecution)
            .where(TransformationExecution.file_checksum == checksum)
            .order_by(TransformationExecution.created_at.desc())
            .limit(1)
        )
        result = await session.execute(statement)
        return result.scalar_one_or_none()
