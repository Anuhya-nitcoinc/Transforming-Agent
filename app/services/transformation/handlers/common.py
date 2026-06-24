from __future__ import annotations

import csv
import json
import sqlite3
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from app.services.detection.ptc_db_detector import PTCDBDetector
from app.services.mapping.ai_mapper import FieldMapping
from app.services.schema.schema_discovery import SchemaResult
from app.services.transformation.base_handler import TransformResult
from app.services.transformation.field_transformer import FieldTransformer
from app.utils.logger import get_logger

logger = get_logger(__name__)


def apply_mappings(record: dict, mappings: list[FieldMapping]) -> dict:
    transformer = FieldTransformer()
    output: dict[str, Any] = {}
    for mapping in mappings:
        if not mapping.target_field:
            continue
        value = record.get(mapping.source_field) if mapping.source_field else None
        output[mapping.target_field] = transformer.transform_value(value, mapping.transformation_rule, record)
    return output


def ptc_records(file_path: str) -> Iterator[dict]:
    yield from PTCDBDetector().iter_records(file_path)


def csv_records(file_path: str, schema: SchemaResult) -> Iterator[dict]:
    delimiter = schema.raw_schema.get("delimiter", ",")
    encoding = schema.raw_schema.get("encoding", "utf-8")
    with open(file_path, "r", encoding=encoding, errors="replace", newline="") as file:
        yield from csv.DictReader(file, delimiter=delimiter)


def json_records(file_path: str) -> Iterator[dict]:
    with open(file_path, "r", encoding="utf-8", errors="replace") as file:
        payload = json.load(file)
    records = payload if isinstance(payload, list) else [payload]
    for record in records:
        if isinstance(record, dict):
            yield record


def xml_records(file_path: str) -> Iterator[dict]:
    root = ET.parse(file_path).getroot()
    for element in _xml_record_elements(root):
        yield _flatten_xml(element)


def _flatten_xml(element: ET.Element, fields: dict | None = None) -> dict:
    fields = fields or {}
    for child in element:
        if len(child) == 0:
            text = (child.text or "").strip()
            if text:
                fields[child.tag] = text
        else:
            _flatten_xml(child, fields)
    if not fields and element.text:
        fields[element.tag] = element.text.strip()
    return fields


def _xml_record_elements(root: ET.Element) -> list[ET.Element]:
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


def xlsx_records(file_path: str) -> Iterator[dict]:
    from openpyxl import load_workbook

    workbook = load_workbook(file_path, read_only=True, data_only=True)
    sheet = workbook[workbook.sheetnames[0]]
    rows = sheet.iter_rows(values_only=True)
    try:
        headers = [str(value) if value is not None else f"column_{index + 1}" for index, value in enumerate(next(rows))]
    except StopIteration:
        return
    for values in rows:
        yield {header: values[index] if index < len(values) else None for index, header in enumerate(headers)}


def sqlite_records(file_path: str) -> Iterator[dict]:
    with sqlite3.connect(f"file:{file_path}?mode=ro", uri=True) as connection:
        connection.row_factory = sqlite3.Row
        table = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' LIMIT 1"
        ).fetchone()
        if not table:
            return
        for row in connection.execute(f'SELECT * FROM "{table[0]}"'):
            yield dict(row)


def write_json(target_file_path: str, records: Iterable[dict], mappings: list[FieldMapping]) -> TransformResult:
    processed = 0
    failed = 0
    errors: list[str] = []
    if not [mapping for mapping in mappings if mapping.target_field]:
        return TransformResult(False, 0, 0, target_file_path, ["No target fields in mappings"])
    with open(target_file_path, "w", encoding="utf-8") as file:
        file.write("[")
        first = True
        for record in records:
            try:
                output = apply_mappings(record, mappings)
                if not first:
                    file.write(",")
                file.write(json.dumps(output, default=str))
                first = False
                processed += 1
            except Exception as exc:
                failed += 1
                errors.append(str(exc))
        file.write("]")
    return TransformResult(failed == 0, processed, failed, target_file_path, errors)


def write_csv(
    target_file_path: str,
    records: Iterable[dict],
    mappings: list[FieldMapping],
    delimiter: str = ",",
) -> TransformResult:
    processed = 0
    failed = 0
    errors: list[str] = []
    valid_mappings = [mapping for mapping in mappings if mapping.target_field]
    if not valid_mappings:
        return TransformResult(False, 0, 0, target_file_path, ["No target fields in mappings"])
    headers = [mapping.target_field for mapping in valid_mappings]
    with open(target_file_path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=headers, delimiter=delimiter)
        writer.writeheader()
        for record in records:
            try:
                writer.writerow(apply_mappings(record, valid_mappings))
                processed += 1
            except Exception as exc:
                failed += 1
                errors.append(str(exc))
    return TransformResult(failed == 0, processed, failed, target_file_path, errors)


def write_xml(target_file_path: str, records: Iterable[dict], mappings: list[FieldMapping]) -> TransformResult:
    processed = 0
    failed = 0
    errors: list[str] = []
    if not [mapping for mapping in mappings if mapping.target_field]:
        return TransformResult(False, 0, 0, target_file_path, ["No target fields in mappings"])
    with open(target_file_path, "w", encoding="utf-8") as file:
        file.write("<records>")
        for record in records:
            try:
                output = apply_mappings(record, mappings)
                file.write("<record>")
                for key, value in output.items():
                    element = ET.Element(key)
                    element.text = "" if value is None else str(value)
                    file.write(ET.tostring(element, encoding="unicode"))
                file.write("</record>")
                processed += 1
            except Exception as exc:
                failed += 1
                errors.append(str(exc))
        file.write("</records>")
    return TransformResult(failed == 0, processed, failed, target_file_path, errors)


class GenericHandler:
    source_reader = staticmethod(json_records)
    writer = staticmethod(write_json)

    def transform(
        self,
        source_file_path: str,
        target_file_path: str,
        mappings: list[FieldMapping],
        source_schema: SchemaResult,
        target_schema: SchemaResult,
        options: dict,
    ) -> TransformResult:
        Path(target_file_path).parent.mkdir(parents=True, exist_ok=True)
        records = self._records(source_file_path, source_schema)
        if getattr(self.source_reader, "__name__", "") == "ptc_records":
            records = list(records)
            logger.info("PTC_DB parse_result.total_records = %s", len(records))
            logger.info("Approved mappings count = %s", len(mappings))
            if not records:
                logger.error("PTCDBParser returned 0 records - check parser")
                return TransformResult(False, 0, 0, target_file_path, ["PTCDBParser returned 0 records"])
            if not mappings:
                logger.error("No mappings provided to handler")
                return TransformResult(False, 0, 0, target_file_path, ["No mappings provided to handler"])
        if self.writer is write_csv:
            result = self.writer(target_file_path, records, mappings, options.get("output_delimiter", ","))
        else:
            result = self.writer(target_file_path, records, mappings)
        if getattr(self.source_reader, "__name__", "") == "ptc_records":
            logger.info("PTC_DB transform wrote %s rows to %s", result.records_processed, target_file_path)
        return result

    def _records(self, source_file_path: str, source_schema: SchemaResult):
        if self.source_reader is csv_records:
            return self.source_reader(source_file_path, source_schema)
        return self.source_reader(source_file_path)
