from __future__ import annotations

from app.services.transformation.handlers.common import GenericHandler, write_csv, xlsx_records


class XLSXToCSVHandler(GenericHandler):
    source_reader = staticmethod(xlsx_records)
    writer = staticmethod(write_csv)
