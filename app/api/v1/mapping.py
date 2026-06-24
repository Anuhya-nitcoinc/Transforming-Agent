from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.execution import TransformationExecution
from app.models.mapping import MappingRepository
from app.services.mapping.knowledge_base import MappingKnowledgeBase
from app.tasks.mapping_tasks import run_ai_mapping
from app.tasks.transform_tasks import run_transformation

router = APIRouter(prefix="/mapping", tags=["mapping"])


class MappingRunRequest(BaseModel):
    execution_id: str
    integration_id: str | None = None


class ApproveRequest(BaseModel):
    approved_by: str


class RejectRequest(BaseModel):
    correct_target_field: str


@router.post("/run")
async def run_mapping(request: MappingRunRequest) -> dict:
    task = run_ai_mapping.delay(execution_id=request.execution_id, integration_id=request.integration_id)
    return {"task_id": task.id, "execution_id": request.execution_id, "status": "mapping_queued"}


@router.get("/{execution_id}")
async def get_mapping(execution_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    execution = await _execution(session, execution_id)
    rows = (
        await session.execute(select(MappingRepository).where(MappingRepository.integration_id == execution.integration_id))
    ).scalars()
    mappings = [_mapping_row(row) for row in rows]
    return {"execution_id": execution_id, "status": execution.status, "mappings": mappings}


@router.get("/{execution_id}/review")
async def get_mapping_review(execution_id: str, session: AsyncSession = Depends(get_db)) -> dict:
    execution = await _execution(session, execution_id)
    rows = await MappingKnowledgeBase().get_manual_review_queue(str(execution.integration_id) if execution.integration_id else None)
    return {"execution_id": execution_id, "mappings": rows}


@router.post("/{mapping_id}/approve")
async def approve_mapping(mapping_id: str, request: ApproveRequest, session: AsyncSession = Depends(get_db)) -> dict:
    await MappingKnowledgeBase().approve_mapping(mapping_id, request.approved_by)
    row = (
        await session.execute(select(MappingRepository).where(MappingRepository.id == UUID(str(mapping_id))))
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Mapping not found")
    pending = (
        await session.execute(
            select(MappingRepository)
            .where(MappingRepository.integration_id == row.integration_id)
            .where(MappingRepository.approved.is_(False))
        )
    ).scalars().first()
    if pending is None:
        execution = (
            await session.execute(
                select(TransformationExecution)
                .where(TransformationExecution.integration_id == row.integration_id)
                .order_by(TransformationExecution.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if execution:
            run_transformation.delay(execution_id=str(execution.id))
    return {"mapping_id": mapping_id, "approved": True}


@router.post("/{mapping_id}/reject")
async def reject_mapping(mapping_id: str, request: RejectRequest, session: AsyncSession = Depends(get_db)) -> dict:
    row = (
        await session.execute(select(MappingRepository).where(MappingRepository.id == UUID(str(mapping_id))))
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="Mapping not found")
    row.target_field = request.correct_target_field
    row.approved = True
    row.approved_by = "admin"
    row.auto_approved = False
    await session.commit()
    return {"mapping_id": mapping_id, "approved": True, "target_field": request.correct_target_field}


async def _execution(session: AsyncSession, execution_id: str) -> TransformationExecution:
    execution = (
        await session.execute(select(TransformationExecution).where(TransformationExecution.id == UUID(str(execution_id))))
    ).scalar_one_or_none()
    if execution is None:
        raise HTTPException(status_code=404, detail="Execution not found")
    return execution


def _mapping_row(row: MappingRepository) -> dict:
    return {
        "id": str(row.id),
        "source_field": row.source_field or None,
        "target_field": row.target_field,
        "confidence": row.confidence_score,
        "transformation_rule": row.transformation_rule,
        "approved": row.approved,
        "approved_by": row.approved_by,
        "auto_approved": row.auto_approved,
    }
