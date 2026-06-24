from __future__ import annotations

from pathlib import Path

from app.services.detection.csv_detector import CSVDetector

SAMPLES = Path("sample_files")


def test_comma_delimiter():
    result = CSVDetector().detect(str(SAMPLES / "sample.csv"), "utf-8")
    assert result.delimiter == ","


def test_pipe_delimiter():
    result = CSVDetector().detect(str(SAMPLES / "sample_pipe.csv"), "utf-8")
    assert result.delimiter == "|"


def test_tab_delimiter():
    result = CSVDetector().detect(str(SAMPLES / "sample_tab.csv"), "utf-8")
    assert result.delimiter == "\t"


def test_caret_delimiter():
    result = CSVDetector().detect(str(SAMPLES / "sample_caret.csv"), "utf-8")
    assert result.delimiter == "^"
