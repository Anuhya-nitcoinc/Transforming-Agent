from __future__ import annotations

from pathlib import Path

from app.services.detection.format_detector import FormatDetector
from app.services.detection.ptc_db_detector import PTCDBDetector
from app.services.schema.ptc_db_schema import PTCDBSchemaExtractor
from app.services.schema.schema_discovery import SchemaDiscovery, TypeInferer

SAMPLES = Path("sample_files")


def test_csv_schema_discovers_fields():
    file_path = SAMPLES / "sample.csv"
    detection = FormatDetector().detect(str(file_path))

    schema = SchemaDiscovery().discover(str(file_path), detection)

    assert [field.name for field in schema.fields] == ["id", "name", "email", "created_at"]


def test_ptc_db_schema_has_all_fields():
    parse_result = PTCDBDetector().parse(str(SAMPLES / "sample_ptc.db"))

    schema = PTCDBSchemaExtractor().extract(parse_result)

    assert len(schema.fields) == 68


def test_type_inference_detects_email():
    assert TypeInferer().infer(["ada@example.com", "grace@example.com"]) == "email"


def test_type_inference_detects_datetime():
    assert TypeInferer().infer(["2026-06-01 10:30:00.0", "2026-06-02 11:45:00.0"]) == "datetime"
