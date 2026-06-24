from __future__ import annotations

from pathlib import Path

from app.services.detection.ptc_db_detector import PTCDBDetector


def test_parser_header_not_in_field_0():
    """Field 0 must contain only the sales order ID, not the file header."""
    sample = (
        "DBSTART|b9113f3e-d7f5-4cec-aadf-7eda1f5f79ef|2|@|"
        "BEGIN|2|@|OUT_START|3|@|"
        "9015842|^|1|^|1|^|9027824|^|NB|^|SGAT050707260707001|^|"
        "TEST ACCOUNT|^|615 Carson Street|^||^|BRYAN|^|TX|^|77801|^|"
        "US|^|979-361-3544|^||^|sara.francis@cornerstone-bb.com|^||^||^|"
        "|^||^||^|RGAT050707260707001|^|TEST ACCOUNT|^|615 Carson Street|^|"
        "|^|BRYAN|^|TX|^|77801|^|US|^|979-361-3544|^||^|"
        "sara.francis@cornerstone-bb.com|^||^||^||^||^|BGAT050707260707001|^|"
        "TEST ACCOUNT|^|615 Carson Street|^||^|BRYAN|^|TX|^|77801|^|US|^|"
        "979-361-3544|^||^|sara.francis@cornerstone-bb.com|^||^||^||^||^||^|"
        "20001111.000000|^|SGAT050707260707001|^|20001111.000000|^|"
        "BGAT050707260707001|^|4323-37476|^|2026-05-27 00:00:00.0|^|"
        "PG1500_Screen|^|2026-07-09 00:00:00.0|^|1|^||^|"
        "2026-06-09 02:41:01.0|^|000|^|1|^|140|^|9027824-1|^|WMS Order|^|PTC"
        "#|OUT_END|3|@|END|2|@|"
        "DBEND|b9113f3e-d7f5-4cec-aadf-7eda1f5f79ef|2|@|"
    )
    file_path = Path("agent_tmp/test_ptc_parser_fixed.dat")
    file_path.parent.mkdir(exist_ok=True)
    file_path.write_text(sample)

    result = PTCDBDetector().parse(str(file_path))

    assert result.total_records == 1
    record = result.records[0]
    assert record["sales_order_id"] == "9015842"
    assert "DBSTART" not in record["sales_order_id"]
    assert record["ship_to_phone"] == "979-361-3544"
    assert record["ship_to_email"] == "sara.francis@cornerstone-bb.com"
    assert record["po_number"] == "4323-37476"
    assert record["order_date"] == "2026-05-27 00:00:00.0"
    assert record["product_code"] == "PG1500_Screen"
    assert record["due_date"] == "2026-07-09 00:00:00.0"
    assert record["line_item_id"] == "9027824-1"
    assert record["product_description"] == "WMS Order"
    assert record["created_timestamp"] == "2026-06-09 02:41:01.0"
    assert record["status_code"] == "000"
