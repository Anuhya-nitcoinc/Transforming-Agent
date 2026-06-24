from __future__ import annotations

from app.services.transformation.handlers.common import GenericHandler, write_json, xlsx_records


class XLSXToJSONHandler(GenericHandler):
    source_reader = staticmethod(xlsx_records)
    writer = staticmethod(write_json)
