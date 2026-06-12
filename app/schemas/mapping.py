from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class MappingRepositoryBase(BaseModel):
    integration_id: UUID | None = None
    source_field: str
    target_field: str
    transformation_rule: dict | None = None
    confidence_score: float | None = None
    approved: bool = False
    approved_by: str | None = None
    auto_approved: bool = False


class MappingRepositoryCreate(MappingRepositoryBase):
    pass


class MappingRepositoryRead(MappingRepositoryBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
