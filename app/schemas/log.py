from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TransformationLogRead(BaseModel):
    id: UUID
    execution_id: UUID | None
    correlation_id: UUID | None
    event: str | None
    details: dict | None
    level: str | None
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)
