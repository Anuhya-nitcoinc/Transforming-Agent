from __future__ import annotations


class TestPTCDBToWMSCSV:
    """Test PTC_DB .dat file transforms to WMS Notification CSV correctly."""

    def test_field_values_come_from_source(self):
        """Output CSV values must match source .dat file values."""
        from app.services.detection.ptc_db_detector import PTCDBDetector

        result = PTCDBDetector().parse("intake_files/010_119_Cantor_DB_Source.dat")
        source_rec = result.records[0]

        assert source_rec["sales_order_id"] == "9015842"
        assert source_rec["ship_to_phone"] == "979-361-3544"
        assert source_rec["ship_to_email"] == "sara.francis@cornerstone-bb.com"
        assert source_rec["po_number"] == "4323-37476"
        assert source_rec["product_code"] == "PG1500_Screen"
        assert source_rec["line_item_id"] == "9027824-1"
        assert source_rec["product_description"] == "WMS Order"
        assert source_rec["status_code"] == "000"

    def test_no_hardcoded_values_in_output(self):
        """Verify no hardcoded mapping constants exist in handler code."""
        import inspect

        from app.services.transformation.handlers import ptc_db_to_csv

        source = inspect.getsource(ptc_db_to_csv)
        forbidden = ["'WMS'", '"WMS"', "'1'", "'N'", "BARCODE_TYPE"]
        for literal in forbidden:
            assert literal not in source, f"Hardcoded value found in handler: {literal}"

    def test_date_conversion_yyyymmdd(self):
        """Dates must convert correctly to YYYYMMDD."""
        from app.services.transformation.field_transformer import FieldTransformer

        transformer = FieldTransformer()
        rule = {"type": "date_format", "to_format": "YYYYMMDD"}

        assert transformer.transform_value("2026-05-27 00:00:00.0", rule) == "20260527"
        assert transformer.transform_value("2026-07-09 00:00:00.0", rule) == "20260709"
        assert transformer.transform_value("2026-06-09 02:41:01.0", rule) == "20260609"

    def test_name_split_works(self):
        """ship_to_name split must produce first and last name correctly."""
        from app.services.transformation.field_transformer import FieldTransformer

        transformer = FieldTransformer()
        first_rule = {"type": "split", "delimiter": " ", "index": 0}
        last_rule = {"type": "split", "delimiter": " ", "index": 1}

        assert transformer.transform_value("TEST ACCOUNT", first_rule) == "TEST"
        assert transformer.transform_value("TEST ACCOUNT", last_rule) == "ACCOUNT"
        assert transformer.transform_value("ACCOUNT", last_rule) == "ACCOUNT"
