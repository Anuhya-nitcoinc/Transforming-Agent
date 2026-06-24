from __future__ import annotations

import csv
from pathlib import Path

from tests.test_ptc_db_to_json import _mappings, _schema

from app.services.transformation.handlers.ptc_db_to_csv import PTCDBToCSVHandler


def _run(target_name: str, delimiter: str = ","):
    target = Path("output_files") / target_name
    result = PTCDBToCSVHandler().transform(
        "sample_files/sample_ptc.db",
        str(target),
        _mappings(),
        _schema(),
        _schema(),
        {"output_delimiter": delimiter},
    )
    return result, target


def test_transform_produces_csv_file():
    result, target = _run("test_ptc_output.csv")
    assert result.success is True
    assert target.exists()


def test_csv_has_header_row():
    _, target = _run("test_ptc_header.csv")
    with target.open("r", encoding="utf-8", newline="") as file:
        assert next(csv.reader(file)) == ["order_id", "email"]


def test_csv_correct_delimiter():
    _, target = _run("test_ptc_pipe.csv", "|")
    first_line = target.read_text(encoding="utf-8").splitlines()[0]
    assert first_line == "order_id|email"


def test_csv_record_count_matches_source():
    result, target = _run("test_ptc_count.csv")
    with target.open("r", encoding="utf-8", newline="") as file:
        rows = list(csv.reader(file))
    assert result.records_processed == 1
    assert len(rows) == 2
