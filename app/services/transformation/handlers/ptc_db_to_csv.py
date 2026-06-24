from __future__ import annotations

from app.services.transformation.handlers.common import GenericHandler, ptc_records, write_csv


class PTCDBToCSVHandler(GenericHandler):
    source_reader = staticmethod(ptc_records)
    writer = staticmethod(write_csv)
