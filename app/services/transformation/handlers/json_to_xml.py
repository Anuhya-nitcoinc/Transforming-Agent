from __future__ import annotations

from app.services.transformation.handlers.common import GenericHandler, json_records, write_xml


class JSONToXMLHandler(GenericHandler):
    source_reader = staticmethod(json_records)
    writer = staticmethod(write_xml)
