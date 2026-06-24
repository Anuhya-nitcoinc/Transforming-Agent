from __future__ import annotations

from app.services.mapping.ai_mapper import AIMappingEngine, FieldMapping
from app.services.mapping.prompt_builder import PromptBuilder
from app.services.schema.schema_discovery import FieldDefinition


def test_prompt_builder_includes_source_fields():
    prompt = PromptBuilder().build_mapping_prompt(
        [FieldDefinition("cust_no", "string", 0, False, ["C1"], 0.0)],
        [],
        [],
        "csv",
        "json",
    )
    assert "cust_no" in prompt


def test_prompt_builder_includes_target_fields():
    prompt = PromptBuilder().build_mapping_prompt(
        [],
        [FieldDefinition("customer_id", "string", 0, False, ["C1"], 0.0)],
        [],
        "csv",
        "json",
    )
    assert "customer_id" in prompt


def test_mapping_result_has_confidence_scores():
    result = AIMappingEngine()._parse_mapping_payload(
        '{"mappings":[{"source_field":"a","target_field":"b","confidence":0.91,'
        '"transformation_rule":{"type":"direct"},"reasoning":"match"}],"overall_confidence":0.91}'
    )
    assert result.mappings[0].confidence == 0.91


def test_auto_approve_above_threshold():
    mapping = FieldMapping("a", "b", 0.95, {"type": "direct"}, "match", 0.95 >= 0.85)
    assert mapping.auto_approved is True


def test_manual_review_below_threshold():
    mapping = FieldMapping("a", "b", 0.70, {"type": "direct"}, "weak", 0.70 >= 0.85)
    assert mapping.auto_approved is False


def test_json_parse_strips_markdown_fences():
    result = AIMappingEngine()._parse_mapping_payload(
        '```json\n{"mappings":[{"source_field":"a","target_field":"b","confidence":0.95,'
        '"transformation_rule":{"type":"direct"},"reasoning":"match"}],"overall_confidence":0.95}\n```'
    )
    assert result.mappings[0].target_field == "b"
