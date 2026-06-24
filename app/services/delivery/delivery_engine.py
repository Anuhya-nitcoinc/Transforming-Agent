from __future__ import annotations

from dataclasses import asdict
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import update

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.execution import DeadLetterQueue, TransformationExecution
from app.models.integration import Integration
from app.models.log import TransformationLog
from app.services.delivery.handlers.api_handler import APIHandler
from app.services.delivery.handlers.folder_handler import DeliveryResult, FolderHandler
from app.services.delivery.handlers.sftp_handler import SFTPHandler


class DeliveryEngine:
    HANDLERS = {"folder": FolderHandler, "sftp": SFTPHandler, "mft": SFTPHandler, "api": APIHandler}

    async def deliver(self, execution_id: str, file_path: str, integration: Integration, options: dict | None = None) -> DeliveryResult:
        options = options or {}
        delivery_type = options.get("delivery_type", "folder")
        destination = options.get("destination_path") or integration.destination_path or settings.output_folder
        result = await self.HANDLERS.get(delivery_type, FolderHandler)().deliver(file_path, destination, options)
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(TransformationExecution)
                .where(TransformationExecution.id == UUID(str(execution_id)))
                .values(status="delivered" if result.success else "delivery_failed", completed_at=datetime.now(UTC))
            )
            session.add(TransformationLog(execution_id=UUID(str(execution_id)), event="delivery_completed" if result.success else "delivery_failed", details=asdict(result), level="INFO" if result.success else "ERROR"))
            if not result.success and int(options.get("retry_count", 0)) >= settings.max_retries:
                session.add(DeadLetterQueue(execution_id=UUID(str(execution_id)), failure_reason=result.error, retry_count=settings.max_retries, max_retries=settings.max_retries))
            await session.commit()
        return result
