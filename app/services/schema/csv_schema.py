from __future__ import annotations

import csv

from app.services.detection.format_detector import DetectionResult
from app.services.schema.schema_discovery import SchemaResult, TypeInferer


class CSVSchemaExtractor:
    def extract(self, file_path: str, detection_result: DetectionResult) -> SchemaResult:
        delimiter = detection_result.delimiter or ","
        rows: list[dict] = []
        total_rows = 0
        with open(file_path, "r", encoding=detection_result.encoding, errors="replace", newline="") as file:
            reader = csv.reader(file, delimiter=delimiter)
            try:
                first_row = next(reader)
            except StopIteration:
                return SchemaResult([], [], 0, "csv", {"delimiter": delimiter})
            has_header = bool(detection_result.metadata.get("has_header"))
            field_names = first_row if has_header else [f"column_{index + 1}" for index in range(len(first_row))]
            if not has_header:
                rows.append(self._row_to_dict(field_names, first_row))
                total_rows += 1
            for row in reader:
                total_rows += 1
                if len(rows) < 100:
                    rows.append(self._row_to_dict(field_names, row))
        sample_rows = rows[:5]
        fields = TypeInferer().build_fields(rows, field_names)
        return SchemaResult(
            fields=fields,
            sample_rows=sample_rows,
            total_rows=total_rows,
            source_format="csv",
            raw_schema={"delimiter": delimiter, "has_header": has_header, "columns": field_names},
        )

    def _row_to_dict(self, field_names: list[str], row: list[str]) -> dict:
        return {name: row[index] if index < len(row) else "" for index, name in enumerate(field_names)}
