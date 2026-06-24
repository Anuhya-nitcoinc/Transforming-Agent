from __future__ import annotations

import csv

import pytest

from app.config import settings
from app.services.output.output_generator import OutputGenerator
from app.services.schema.schema_discovery import FieldDefinition, SchemaResult
from app.services.schema.target_schema_seeder import STANDARD_OUTPUT_SCHEMA


class FakeSession:
    async def __aenter__(self):
        return self
    async def __aexit__(self, *args):
        return None
    def add(self, value):
        return None
    async def commit(self):
        return None


def target_schema() -> SchemaResult:
    return SchemaResult(
        fields=[
            FieldDefinition(
                name=field["name"],
                data_type=field.get("data_type") or field.get("type", "string"),
                position=field["position"],
                nullable=not field["required"],
                sample_values=[],
                is_empty_ratio=0,
            )
            for field in STANDARD_OUTPUT_SCHEMA["fields"]
        ],
        sample_rows=[],
        total_rows=0,
        source_format="csv",
        raw_schema=STANDARD_OUTPUT_SCHEMA,
    )


@pytest.mark.asyncio
async def test_csv_output_has_correct_13_columns(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "output_folder", str(tmp_path))
    monkeypatch.setattr("app.services.output.output_generator.AsyncSessionLocal", lambda: FakeSession())
    result = await OutputGenerator().generate("11111111-1111-1111-1111-111111111111", [{"BARCODE": "2920600800"}], "csv", target_schema())
    with open(result.output_file_path, encoding="utf-8", newline="") as file:
        assert len(next(csv.reader(file))) == 13


@pytest.mark.asyncio
async def test_csv_header_matches_target_schema(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "output_folder", str(tmp_path))
    monkeypatch.setattr("app.services.output.output_generator.AsyncSessionLocal", lambda: FakeSession())
    result = await OutputGenerator().generate("11111111-1111-1111-1111-111111111111", [], "csv", target_schema())
    with open(result.output_file_path, encoding="utf-8", newline="") as file:
        assert next(csv.reader(file)) == [field["name"] for field in STANDARD_OUTPUT_SCHEMA["fields"]]


@pytest.mark.asyncio
async def test_none_values_written_as_empty_string(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "output_folder", str(tmp_path))
    monkeypatch.setattr("app.services.output.output_generator.AsyncSessionLocal", lambda: FakeSession())
    result = await OutputGenerator().generate("11111111-1111-1111-1111-111111111111", [{"BARCODE": None}], "csv", target_schema())
    with open(result.output_file_path, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert rows[0]["BARCODE"] == ""


@pytest.mark.asyncio
async def test_record_count_matches_source(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "output_folder", str(tmp_path))
    monkeypatch.setattr("app.services.output.output_generator.AsyncSessionLocal", lambda: FakeSession())
    result = await OutputGenerator().generate("11111111-1111-1111-1111-111111111111", [{"BARCODE": "1"}, {"BARCODE": "2"}], "csv", target_schema())
    assert result.records_written == 2


@pytest.mark.asyncio
async def test_md5_checksum_calculated(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "output_folder", str(tmp_path))
    monkeypatch.setattr("app.services.output.output_generator.AsyncSessionLocal", lambda: FakeSession())
    result = await OutputGenerator().generate("11111111-1111-1111-1111-111111111111", [{"BARCODE": "1"}], "csv", target_schema())
    assert len(result.checksum_md5) == 32
