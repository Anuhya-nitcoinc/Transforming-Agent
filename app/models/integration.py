from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, String, func, text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Integration(Base):
    __tablename__ = "integrations"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    integration_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    source_path: Mapped[str | None] = mapped_column(String(500))
    destination_path: Mapped[str | None] = mapped_column(String(500))
    target_template_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("target_templates.id"))
    source_format: Mapped[str | None] = mapped_column(String(50))
    output_format: Mapped[str | None] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(50), nullable=False, server_default="active")
    confidence_threshold: Mapped[float] = mapped_column(Float, nullable=False, server_default="0.85")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    target_template: Mapped["TargetTemplate | None"] = relationship(
        "TargetTemplate",
        foreign_keys=[target_template_id],
        post_update=True,
    )
    templates: Mapped[list["TargetTemplate"]] = relationship(
        "TargetTemplate",
        back_populates="integration",
        foreign_keys="TargetTemplate.integration_id",
    )
    mappings: Mapped[list["MappingRepository"]] = relationship(back_populates="integration")
    executions: Mapped[list["TransformationExecution"]] = relationship(back_populates="integration")
