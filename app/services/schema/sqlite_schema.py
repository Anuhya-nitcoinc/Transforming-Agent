from __future__ import annotations

import sqlite3

from app.services.detection.format_detector import DetectionResult
from app.services.detection.sqlite_detector import SQLiteDetector
from app.services.schema.schema_discovery import FieldDefinition, SchemaResult


class SQLiteSchemaExtractor:
    def extract(self, file_path: str, detection_result: DetectionResult) -> SchemaResult:
        detector = SQLiteDetector()
        tables = detector.get_tables(file_path)
        raw_tables = {table: detector.get_schema(file_path, table) for table in tables}
        fields: list[FieldDefinition] = []
        sample_rows: list[dict] = []
        total_rows = 0
        if tables:
            table = tables[0]
            table_schema = raw_tables[table]
            fields = [
                FieldDefinition(
                    name=column["name"],
                    data_type=self._normalize_type(column["type"]),
                    position=index,
                    nullable=not column["notnull"],
                    sample_values=[],
                    is_empty_ratio=0.0,
                )
                for index, column in enumerate(table_schema)
            ]
            with sqlite3.connect(f"file:{file_path}?mode=ro", uri=True) as connection:
                connection.row_factory = sqlite3.Row
                sample_rows = [dict(row) for row in connection.execute(f'SELECT * FROM "{table}" LIMIT 5')]
                total_rows = connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        return SchemaResult(fields, sample_rows, total_rows, "sqlite", {"tables": raw_tables})

    def _normalize_type(self, value: str) -> str:
        upper = value.upper()
        if "INT" in upper:
            return "integer"
        if any(token in upper for token in ("REAL", "FLOA", "DOUB", "NUM")):
            return "float"
        return "string"
