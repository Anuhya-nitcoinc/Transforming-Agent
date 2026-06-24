from __future__ import annotations

import xml.etree.ElementTree as ET

from app.services.detection.format_detector import DetectionResult
from app.services.schema.schema_discovery import SchemaResult, TypeInferer


class XMLSchemaExtractor:
    def extract(self, file_path: str, detection_result: DetectionResult) -> SchemaResult:
        tree = ET.parse(file_path)
        root = tree.getroot()
        record_elements = self._record_elements(root)
        rows = [self._flatten_xml(element) for element in record_elements[:100]] or [self._flatten_xml(root)]
        fields = TypeInferer().build_fields(rows)
        return SchemaResult(fields, rows[:5], len(record_elements) or 1, "xml", {"root_tag": root.tag})

    def _flatten_xml(self, element: ET.Element, fields: dict | None = None) -> dict:
        fields = fields or {}
        for child in element:
            if len(child) == 0:
                text = (child.text or "").strip()
                if text:
                    fields[child.tag] = text
            else:
                self._flatten_xml(child, fields)
        if not fields and element.text:
            fields[element.tag] = element.text.strip()
        return fields

    def _record_elements(self, root: ET.Element) -> list[ET.Element]:
        best: list[ET.Element] = []

        def visit(element: ET.Element) -> None:
            nonlocal best
            groups: dict[str, list[ET.Element]] = {}
            for child in element:
                groups.setdefault(child.tag, []).append(child)
            for group in groups.values():
                if len(group) > len(best):
                    best = group
            for child in element:
                visit(child)

        visit(root)
        return best or list(root) or [root]
