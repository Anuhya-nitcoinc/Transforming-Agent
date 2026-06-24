from __future__ import annotations

from app.services.transformation.handlers.common import GenericHandler, write_csv, xml_records


class XMLToCSVHandler(GenericHandler):
    source_reader = staticmethod(xml_records)
    writer = staticmethod(write_csv)
