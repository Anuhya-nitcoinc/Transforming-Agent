from __future__ import annotations

from app.services.detection.edi_x12_parser import EDIX12Parser
from app.services.detection.format_detector import DetectionResult
from app.services.schema.schema_discovery import SchemaResult, TypeInferer


class EDISchemaExtractor:
    def extract(self, file_path: str, detection_result: DetectionResult) -> SchemaResult:
        records = EDIX12Parser().parse(file_path).records
        fields = TypeInferer().build_fields(records)
        return SchemaResult(fields, records[:5], len(records), "edi", {"parser": "x12"})
