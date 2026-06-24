from __future__ import annotations

from datetime import datetime

from app.services.transformation.field_transformer import FieldTransformer


def test_current_date_returns_today_yyyymmdd():
    assert FieldTransformer().transform_value(None, {"type": "current_date", "format": "YYYYMMDD"}) == datetime.now().strftime("%Y%m%d")


def test_date_format_converts_ptc_db_timestamp():
    assert FieldTransformer().transform_value("2026-05-27 00:00:00.0", {"type": "date_format", "to": "YYYYMMDD"}) == "20260527"


def test_split_returns_first_word():
    assert FieldTransformer().transform_value("Jane Doe", {"type": "split", "delimiter": " ", "index": 0}) == "Jane"


def test_split_index_out_of_range_returns_full():
    assert FieldTransformer().transform_value("Jane", {"type": "split", "delimiter": " ", "index": 4}) == "Jane"
