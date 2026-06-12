from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TransformationExecutionRead(BaseModel):
    id: UUID
    integration_id: UUID | None
    celery_task_id: str | None
    file_name: str | None
    file_path: str | None
    source_format: str | None
    target_format: str | None
    status: str
    records_total: int
    records_processed: int
    records_failed: int
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    correlation_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DeadLetterQueueRead(BaseModel):
    id: UUID
    execution_id: UUID | None
    celery_task_id: str | None
    failure_reason: str | None
    retry_count: int
    max_retries: int
    next_retry_at: datetime | None
    resolved: bool
    resolved_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
