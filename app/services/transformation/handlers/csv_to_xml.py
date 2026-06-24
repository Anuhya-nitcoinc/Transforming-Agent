from __future__ import annotations

from app.services.transformation.handlers.common import GenericHandler, csv_records, write_xml


class CSVToXMLHandler(GenericHandler):
    source_reader = staticmethod(csv_records)
    writer = staticmethod(write_xml)
