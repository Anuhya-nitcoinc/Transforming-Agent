from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class IntegrationBase(BaseModel):
    integration_name: str
    source_path: str | None = None
    destination_path: str | None = None
    target_template_id: UUID | None = None
    source_format: str | None = None
    output_format: str | None = None
    status: str = "active"
    confidence_threshold: float = 0.85


class IntegrationCreate(IntegrationBase):
    pass


class IntegrationRead(IntegrationBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
