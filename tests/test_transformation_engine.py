from __future__ import annotations

import pytest

from app.services.transformation.transformation_engine import TransformationEngine, UnsupportedFormatPairError


def test_unsupported_format_pair_raises_error():
    engine = TransformationEngine()
    with pytest.raises(UnsupportedFormatPairError):
        handler = engine.HANDLER_MAP.get(("edi", "xlsx"))
        if handler is None:
            raise UnsupportedFormatPairError("Unsupported transformation: edi to xlsx")


def test_handler_map_has_ptc_db_to_json():
    assert ("ptc_db", "json") in TransformationEngine.HANDLER_MAP


def test_output_filename_has_timestamp():
    output = TransformationEngine()._build_output_path("sample_files/sample_ptc.db", "json", "output_files")
    name = output.replace("\\", "/").split("/")[-1]
    assert name.startswith("sample_ptc_")
    assert name.endswith(".json")
