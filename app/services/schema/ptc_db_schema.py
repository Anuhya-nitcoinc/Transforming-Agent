from __future__ import annotations

from app.services.detection.ptc_db_detector import PTCDBParseResult, PTC_DB_FIELDS
from app.services.schema.schema_discovery import SchemaResult, TypeInferer


class PTCDBSchemaExtractor:
    def extract(self, parse_result: PTCDBParseResult) -> SchemaResult:
        rows = parse_result.records[:100]
        fields = TypeInferer().build_fields(rows, PTC_DB_FIELDS)
        return SchemaResult(
            fields=fields,
            sample_rows=parse_result.records[:5],
            total_rows=parse_result.total_records,
            source_format="ptc_db",
            raw_schema={
                "session_id": parse_result.session_id,
                "version": parse_result.version,
                "fields": PTC_DB_FIELDS,
                "parse_errors": parse_result.parse_errors,
            },
        )
