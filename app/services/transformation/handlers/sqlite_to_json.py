from __future__ import annotations

from app.services.transformation.handlers.common import GenericHandler, sqlite_records, write_json


class SQLiteToJSONHandler(GenericHandler):
    source_reader = staticmethod(sqlite_records)
    writer = staticmethod(write_json)
