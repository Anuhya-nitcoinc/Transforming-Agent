from __future__ import annotations

from app.services.transformation.handlers.common import GenericHandler, write_json, xml_records


class XMLToJSONHandler(GenericHandler):
    source_reader = staticmethod(xml_records)
    writer = staticmethod(write_json)
