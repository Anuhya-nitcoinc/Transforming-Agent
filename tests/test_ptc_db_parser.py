from __future__ import annotations

from pathlib import Path

from app.services.detection.format_detector import FormatDetector
from app.services.detection.ptc_db_detector import PTCDBDetector


PTC_SAMPLE = "DBSTART|b9113f3e-d7f5-4cec-aadf-7eda1f5f79ef|2|@|BEGIN|2|@|OUT_START|3|@|9015842|^|1|^|1|^|9027824|^|NB|^|SGAT050707260707001|^|TEST ACCOUNT|^|615 Carson Street|^||^|BRYAN|^|TX|^|77801|^|US|^|979-361-3544|^||^|sara.francis@cornerstone-bb.com|^||^||^||^||^||^|RGAT050707260707001|^|TEST ACCOUNT|^|615 Carson Street|^||^|BRYAN|^|TX|^|77801|^|US|^|979-361-3544|^||^|sara.francis@cornerstone-bb.com|^||^||^||^||^|BGAT050707260707001|^|TEST ACCOUNT|^|615 Carson Street|^||^|BRYAN|^|TX|^|77801|^|US|^|979-361-3544|^||^|sara.francis@cornerstone-bb.com|^||^||^||^||^||^|20001111.000000|^|SGAT050707260707001|^|20001111.000000|^|BGAT050707260707001|^|4323-37476|^|2026-05-27 00:00:00.0|^|PG1500_Screen|^|2026-07-09 00:00:00.0|^|1|^||^|2026-06-09 02:41:01.0|^|000|^|1|^|140|^|9027824-1|^|WMS Order|^|PTC|#|OUT_END|3|@|END|2|@|DBEND|b9113f3e-d7f5-4cec-aadf-7eda1f5f79ef|2|@|"
PTC_FILE = Path("sample_files/sample_ptc.db")


def test_ptc_db_detected():
    result = FormatDetector().detect(str(PTC_FILE))

    assert result.format_type == "ptc_db"


def test_ptc_db_parse_record_count():
    result = PTCDBDetector().parse(str(PTC_FILE))

    assert result.total_records == 1


def test_ptc_db_field_mapping():
    result = PTCDBDetector().parse(str(PTC_FILE))

    assert result.records[0]["sales_order_id"] == "9015842"


def test_ptc_db_ship_to_email():
    result = PTCDBDetector().parse(str(PTC_FILE))

    assert result.records[0]["ship_to_email"] == "sara.francis@cornerstone-bb.com"


def test_ptc_db_product_code():
    result = PTCDBDetector().parse(str(PTC_FILE))

    assert result.records[0]["product_code"] == "PG1500_Screen"
