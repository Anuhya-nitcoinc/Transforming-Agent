from __future__ import annotations

import json
from pathlib import Path

from app.services.detection.ptc_db_detector import PTC_DB_FIELDS
from app.services.mapping.ai_mapper import FieldMapping
from app.services.schema.schema_discovery import FieldDefinition, SchemaResult
from app.services.transformation.handlers.ptc_db_to_json import PTCDBToJSONHandler


def _schema() -> SchemaResult:
    fields = [FieldDefinition(name, "string", index, True, [], 0.0) for index, name in enumerate(PTC_DB_FIELDS)]
    return SchemaResult(fields, [], 1, "ptc_db", {})


def _mappings() -> list[FieldMapping]:
    return [
        FieldMapping("sales_order_id", "order_id", 1.0, {"type": "direct"}, "test", True),
        FieldMapping("ship_to_email", "email", 1.0, {"type": "direct"}, "test", True),
    ]


def _run(target_name: str):
    target = Path("output_files") / target_name
    result = PTCDBToJSONHandler().transform(
        "sample_files/sample_ptc.db",
        str(target),
        _mappings(),
        _schema(),
        _schema(),
        {},
    )
    return result, json.loads(target.read_text(encoding="utf-8"))


def test_transform_produces_json_file():
    result, _ = _run("test_ptc_output.json")
    assert Path(result.output_file_path).exists()


def test_output_has_correct_record_count():
    result, payload = _run("test_ptc_count.json")
    assert result.records_processed == 1
    assert len(payload) == 1


def test_field_mapping_applied_correctly():
    _, payload = _run("test_ptc_mapping.json")
    assert payload[0]["order_id"] == "9015842"


def test_email_field_present_in_output():
    _, payload = _run("test_ptc_email.json")
    assert payload[0]["email"] == "sara.francis@cornerstone-bb.com"
