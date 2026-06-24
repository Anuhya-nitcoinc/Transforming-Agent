from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from app.services.detection.format_detector import DetectionResult


@dataclass(slots=True)
class FieldDefinition:
    name: str
    data_type: str
    position: int
    nullable: bool
    sample_values: list
    is_empty_ratio: float

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(slots=True)
class SchemaResult:
    fields: list[FieldDefinition]
    sample_rows: list[dict]
    total_rows: int
    source_format: str
    raw_schema: dict

    def to_dict(self) -> dict:
        return {
            "fields": [field.to_dict() for field in self.fields],
            "sample_rows": self.sample_rows,
            "total_rows": self.total_rows,
            "source_format": self.source_format,
            "raw_schema": self.raw_schema,
        }


class TypeInferer:
    date_formats = [
        "%Y-%m-%d",
        "%m/%d/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
    ]
    email_pattern = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone_pattern = re.compile(r"^\+?[\d\s().-]{7,}$")

    def infer(self, values: list[Any]) -> str:
        non_empty = [str(value).strip() for value in values if value not in (None, "")]
        if not non_empty:
            return "string"
        if all(self.email_pattern.match(value) for value in non_empty):
            return "email"
        if all(self.phone_pattern.match(value) and any(char.isdigit() for char in value) for value in non_empty):
            return "phone"
        if all(self._is_int(value) for value in non_empty):
            return "integer"
        if all(self._is_float(value) for value in non_empty):
            return "float"
        if all(self._is_datetime(value) for value in non_empty):
            return "datetime"
        if all(value.lower() in {"true", "false", "yes", "no", "0", "1"} for value in non_empty):
            return "boolean"
        return "string"

    def build_fields(self, rows: list[dict], field_names: list[str] | None = None) -> list[FieldDefinition]:
        if field_names is None:
            field_names = list(dict.fromkeys(name for row in rows for name in row.keys()))
        total = max(len(rows), 1)
        fields: list[FieldDefinition] = []
        for position, name in enumerate(field_names):
            values = [row.get(name) for row in rows]
            empty_count = sum(1 for value in values if value in (None, ""))
            samples = [value for value in values if value not in (None, "")][:5]
            fields.append(
                FieldDefinition(
                    name=name,
                    data_type=self.infer(values),
                    position=position,
                    nullable=empty_count > 0,
                    sample_values=samples,
                    is_empty_ratio=empty_count / total,
                )
            )
        return fields

    def _is_int(self, value: str) -> bool:
        try:
            int(value)
            return "." not in value
        except ValueError:
            return False

    def _is_float(self, value: str) -> bool:
        try:
            float(value)
            return True
        except ValueError:
            return False

    def _is_datetime(self, value: str) -> bool:
        return any(self._matches_datetime(value, fmt) for fmt in self.date_formats)

    def _matches_datetime(self, value: str, fmt: str) -> bool:
        try:
            datetime.strptime(value, fmt)
            return True
        except ValueError:
            return False


class SchemaDiscovery:
    def discover(self, file_path: str, detection_result: DetectionResult) -> SchemaResult:
        if detection_result.format_type == "csv":
            from app.services.schema.csv_schema import CSVSchemaExtractor

            return CSVSchemaExtractor().extract(file_path, detection_result)
        if detection_result.format_type == "json":
            from app.services.schema.json_schema import JSONSchemaExtractor

            return JSONSchemaExtractor().extract(file_path, detection_result)
        if detection_result.format_type == "xml":
            from app.services.schema.xml_schema import XMLSchemaExtractor

            return XMLSchemaExtractor().extract(file_path, detection_result)
        if detection_result.format_type == "xlsx":
            from app.services.schema.xlsx_schema import XLSXSchemaExtractor

            return XLSXSchemaExtractor().extract(file_path, detection_result)
        if detection_result.format_type == "sqlite":
            from app.services.schema.sqlite_schema import SQLiteSchemaExtractor

            return SQLiteSchemaExtractor().extract(file_path, detection_result)
        if detection_result.format_type == "ptc_db":
            from app.services.detection.ptc_db_detector import PTCDBDetector
            from app.services.schema.ptc_db_schema import PTCDBSchemaExtractor

            return PTCDBSchemaExtractor().extract(PTCDBDetector().parse(file_path))
        if detection_result.format_type == "edi":
            from app.services.schema.edi_schema import EDISchemaExtractor

            return EDISchemaExtractor().extract(file_path, detection_result)
        return SchemaResult([], [], 0, detection_result.format_type, {"message": "schema discovery unsupported"})
