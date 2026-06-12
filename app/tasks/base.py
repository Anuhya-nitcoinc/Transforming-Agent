from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from celery import Task
from sqlalchemy import update

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.execution import DeadLetterQueue, TransformationExecution
from app.models.log import TransformationLog
from app.utils.logger import get_logger

logger = get_logger(__name__)


class BaseTransformationTask(Task):
    abstract = True

    def on_failure(self, exc: BaseException, task_id: str, args: tuple, kwargs: dict, einfo: Any) -> None:
        execution_id = kwargs.get("execution_id")
        asyncio.run(self._record_failure(task_id, execution_id, str(exc), self.request.retries))
        logger.error(
            "Task failed and was captured in dead letter queue",
            extra={"task_id": task_id, "execution_id": execution_id, "error": str(exc)},
        )

    def on_retry(self, exc: BaseException, task_id: str, args: tuple, kwargs: dict, einfo: Any) -> None:
        logger.warning(
            "Task retry scheduled",
            extra={"task_id": task_id, "retry_count": self.request.retries, "error": str(exc)},
        )

    def on_success(self, retval: Any, task_id: str, args: tuple, kwargs: dict) -> None:
        execution_id = kwargs.get("execution_id")
        if execution_id:
            asyncio.run(self._mark_completed(execution_id))
        logger.info("Task completed", extra={"task_id": task_id, "execution_id": execution_id})

    async def _record_failure(
        self,
        task_id: str,
        execution_id: str | UUID | None,
        failure_reason: str,
        retry_count: int,
    ) -> None:
        parsed_execution_id = UUID(str(execution_id)) if execution_id else None
        async with AsyncSessionLocal() as session:
            session.add(
                DeadLetterQueue(
                    execution_id=parsed_execution_id,
                    celery_task_id=task_id,
                    failure_reason=failure_reason,
                    retry_count=retry_count,
                    max_retries=settings.max_retries,
                    next_retry_at=datetime.now(UTC) + timedelta(minutes=5),
                )
            )
            if parsed_execution_id:
                await session.execute(
                    update(TransformationExecution)
                    .where(TransformationExecution.id == parsed_execution_id)
                    .values(status="failed", error_message=failure_reason, completed_at=datetime.now(UTC))
                )
                session.add(
                    TransformationLog(
                        execution_id=parsed_execution_id,
                        event="task_failed",
                        details={"task_id": task_id, "failure_reason": failure_reason},
                        level="ERROR",
                    )
                )
            await session.commit()

    async def _mark_completed(self, execution_id: str | UUID) -> None:
        parsed_execution_id = UUID(str(execution_id))
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(TransformationExecution)
                .where(TransformationExecution.id == parsed_execution_id)
                .values(status="completed", completed_at=datetime.now(UTC))
            )
            session.add(
                TransformationLog(
                    execution_id=parsed_execution_id,
                    event="task_completed",
                    details={},
                    level="INFO",
                )
            )
            await session.commit()
