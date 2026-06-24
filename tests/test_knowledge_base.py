from __future__ import annotations

import pytest

from app.services.mapping.ai_mapper import FieldMapping
from app.services.mapping.knowledge_base import MappingKnowledgeBase


@pytest.mark.asyncio
async def test_save_and_retrieve_mapping():
    kb = MappingKnowledgeBase()
    mapping = FieldMapping("kb_source_save", "kb_target_save", 0.95, {"type": "direct"}, "test", True)
    await kb.save_mappings(None, [mapping])

    found = await kb.find_existing_mapping(None, "kb_source_save", "kb_target_save")

    assert found is not None
    assert found.target_field == "kb_target_save"


@pytest.mark.asyncio
async def test_approved_mapping_returned():
    kb = MappingKnowledgeBase()
    mapping = FieldMapping("kb_source_approved", "kb_target_approved", 0.96, {"type": "direct"}, "test", True)
    await kb.save_mappings(None, [mapping])

    rows = await kb.get_all_approved_mappings(None)

    assert any(row["target_field"] == "kb_target_approved" for row in rows)


@pytest.mark.asyncio
async def test_unapproved_mapping_not_returned():
    kb = MappingKnowledgeBase()
    mapping = FieldMapping("kb_source_low", "kb_target_low", 0.40, {"type": "direct"}, "test", False)
    await kb.save_mappings(None, [mapping])

    found = await kb.find_existing_mapping(None, "kb_source_low", "kb_target_low")

    assert found is None


@pytest.mark.asyncio
async def test_approve_mapping_sets_flag():
    kb = MappingKnowledgeBase()
    mapping = FieldMapping("kb_source_manual", "kb_target_manual", 0.40, {"type": "direct"}, "test", False)
    await kb.save_mappings(None, [mapping])
    pending = await kb.get_manual_review_queue(None)
    row = next(item for item in pending if item["target_field"] == "kb_target_manual")

    await kb.approve_mapping(row["id"], "tester")
    approved = await kb.find_existing_mapping(None, "kb_source_manual", "kb_target_manual")

    assert approved is not None


@pytest.mark.asyncio
async def test_manual_review_queue_returns_unapproved():
    kb = MappingKnowledgeBase()
    mapping = FieldMapping("kb_source_queue", "kb_target_queue", 0.30, {"type": "direct"}, "test", False)
    await kb.save_mappings(None, [mapping])

    pending = await kb.get_manual_review_queue(None)

    assert any(row["target_field"] == "kb_target_queue" for row in pending)
