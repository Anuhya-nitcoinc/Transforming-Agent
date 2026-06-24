from __future__ import annotations

from pathlib import Path

from app.services.detection.format_detector import FormatDetector

SAMPLES = Path("sample_files")


def test_detect_json():
    assert FormatDetector().detect(str(SAMPLES / "sample.json")).format_type == "json"


def test_detect_xml():
    assert FormatDetector().detect(str(SAMPLES / "sample.xml")).format_type == "xml"


def test_detect_ptc_db():
    assert FormatDetector().detect(str(SAMPLES / "sample_ptc.db")).format_type == "ptc_db"


def test_detect_csv_comma():
    result = FormatDetector().detect(str(SAMPLES / "sample.csv"))
    assert result.format_type == "csv"
    assert result.delimiter == ","


def test_detect_csv_pipe():
    result = FormatDetector().detect(str(SAMPLES / "sample_pipe.csv"))
    assert result.format_type == "csv"
    assert result.delimiter == "|"
