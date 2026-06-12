from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class TargetTemplateBase(BaseModel):
    integration_id: UUID | None = None
    template_name: str
    template_type: str | None = None
    template_definition: dict
    sample_file_path: str | None = None
    version: int = 1
    is_active: bool = True


class TargetTemplateCreate(TargetTemplateBase):
    pass


class TargetTemplateRead(TargetTemplateBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
