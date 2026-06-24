from __future__ import annotations

from app.services.detection.format_detector import DetectionResult
from app.services.schema.schema_discovery import SchemaResult, TypeInferer


class XLSXSchemaExtractor:
    def extract(self, file_path: str, detection_result: DetectionResult) -> SchemaResult:
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise RuntimeError("openpyxl is required for XLSX schema discovery") from exc

        workbook = load_workbook(file_path, read_only=True, data_only=True)
        sheet = workbook[workbook.sheetnames[0]]
        iterator = sheet.iter_rows(values_only=True)
        try:
            header = [str(value) if value is not None else f"column_{index + 1}" for index, value in enumerate(next(iterator))]
        except StopIteration:
            return SchemaResult([], [], 0, "xlsx", {"sheets": workbook.sheetnames})
        rows: list[dict] = []
        total_rows = 0
        for values in iterator:
            total_rows += 1
            if len(rows) < 100:
                rows.append({name: values[index] if index < len(values) else None for index, name in enumerate(header)})
        fields = TypeInferer().build_fields(rows, header)
        return SchemaResult(fields, rows[:5], total_rows, "xlsx", {"sheets": workbook.sheetnames, "sheet": sheet.title})
