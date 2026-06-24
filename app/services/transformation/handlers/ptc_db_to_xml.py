from __future__ import annotations

from app.services.transformation.handlers.common import GenericHandler, ptc_records, write_xml


class PTCDBToXMLHandler(GenericHandler):
    source_reader = staticmethod(ptc_records)
    writer = staticmethod(write_xml)
