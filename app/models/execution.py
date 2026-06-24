from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func, text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TransformationExecution(Base):
    __tablename__ = "transformation_executions"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    integration_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("integrations.id"))
    celery_task_id: Mapped[str | None] = mapped_column(String(255))
    file_name: Mapped[str | None] = mapped_column(String(500))
    file_path: Mapped[str | None] = mapped_column(String(500))
    file_checksum: Mapped[str | None] = mapped_column(String(32))
    source_format: Mapped[str | None] = mapped_column(String(50))
    target_format: Mapped[str | None] = mapped_column(String(50))
    target_template_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("target_templates.id"))
    output_file_path: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(50), nullable=False, server_default="pending", index=True)
    records_total: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    records_processed: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    records_failed: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    correlation_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True),
        nullable=False,
        server_default=text("gen_random_uuid()"),
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )

    integration: Mapped["Integration | None"] = relationship(back_populates="executions")
    logs: Mapped[list["TransformationLog"]] = relationship(back_populates="execution")
    dead_letter_items: Mapped[list["DeadLetterQueue"]] = relationship(back_populates="execution")


class DeadLetterQueue(Base):
    __tablename__ = "dead_letter_queue"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    execution_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), ForeignKey("transformation_executions.id"))
    celery_task_id: Mapped[str | None] = mapped_column(String(255))
    failure_reason: Mapped[str | None] = mapped_column(Text)
    retry_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, server_default="3")
    next_retry_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    resolved: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"), index=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    execution: Mapped["TransformationExecution | None"] = relationship(back_populates="dead_letter_items")
