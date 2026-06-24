from __future__ import annotations

import json

from app.services.detection.format_detector import DetectionResult
from app.services.schema.schema_discovery import SchemaResult, TypeInferer


class JSONSchemaExtractor:
    def extract(self, file_path: str, detection_result: DetectionResult) -> SchemaResult:
        with open(file_path, "r", encoding=detection_result.encoding, errors="replace") as file:
            payload = json.load(file)
        records = payload if isinstance(payload, list) else [payload]
        rows = [record for record in records[:100] if isinstance(record, dict)]
        fields = TypeInferer().build_fields(rows)
        return SchemaResult(fields, rows[:5], len(records), "json", {"root_type": type(payload).__name__})
