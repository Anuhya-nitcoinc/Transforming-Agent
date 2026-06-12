from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TargetTemplate(Base):
    __tablename__ = "target_templates"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    integration_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("integrations.id"))
    template_name: Mapped[str] = mapped_column(String(255), nullable=False)
    template_type: Mapped[str | None] = mapped_column(String(50))
    template_definition: Mapped[dict] = mapped_column(JSONB, nullable=False)
    sample_file_path: Mapped[str | None] = mapped_column(String(500))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("true"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    integration: Mapped["Integration | None"] = relationship(
        "Integration",
        back_populates="templates",
        foreign_keys=[integration_id],
    )
