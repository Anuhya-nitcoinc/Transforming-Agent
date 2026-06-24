from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator


FIELD_MAP = {
    0: "sales_order_id",
    1: "line_number",
    2: "sub_line_number",
    3: "production_order_id",
    4: "order_type_flag",
    5: "ship_to_account_code",
    6: "ship_to_name",
    7: "ship_to_address1",
    8: "ship_to_address2",
    9: "ship_to_city",
    10: "ship_to_state",
    11: "ship_to_zip",
    12: "ship_to_country",
    13: "ship_to_phone",
    14: "ship_to_fax",
    15: "ship_to_email",
    16: "ship_to_extra1",
    17: "ship_to_extra2",
    18: "ship_to_extra3",
    19: "ship_to_extra4",
    20: "remit_to_account_code",
    21: "remit_to_name",
    22: "remit_to_address1",
    23: "remit_to_address2",
    24: "remit_to_city",
    25: "remit_to_state",
    26: "remit_to_zip",
    27: "remit_to_country",
    28: "remit_to_phone",
    29: "remit_to_fax",
    30: "remit_to_email",
    31: "remit_to_extra1",
    32: "remit_to_extra2",
    33: "remit_to_extra3",
    34: "remit_to_extra4",
    35: "bill_to_account_code",
    36: "bill_to_name",
    37: "bill_to_address1",
    38: "bill_to_address2",
    39: "bill_to_city",
    40: "bill_to_state",
    41: "bill_to_zip",
    42: "bill_to_country",
    43: "bill_to_phone",
    44: "bill_to_fax",
    45: "bill_to_email",
    46: "bill_to_extra1",
    47: "bill_to_extra2",
    48: "bill_to_extra3",
    49: "bill_to_extra4",
    50: "numeric_id1",
    51: "numeric_id2",
    52: "numeric_id3",
    53: "numeric_id4",
    54: "bill_to_account_code2",
    55: "po_number",
    56: "order_date",
    57: "product_code",
    58: "due_date",
    59: "quantity",
    60: "extra_field1",
    61: "created_timestamp",
    62: "status_code",
    63: "flag1",
    64: "flag2",
    65: "line_item_id",
    66: "product_description",
    67: "source_system",
}

PTC_DB_FIELDS = [FIELD_MAP[index] for index in sorted(FIELD_MAP)]


@dataclass(slots=True)
class PTCDBParseResult:
    session_id: str
    version: str
    total_records: int
    records: list[dict]
    parse_errors: list[str]


class PTCDBDetector:
    def detect(self, file_path: str) -> bool:
        with open(file_path, "rb") as file:
            return file.read(20).decode("utf-8", errors="ignore").startswith("DBSTART|")

    def parse(self, file_path: str) -> PTCDBParseResult:
        header = self._read_header(file_path)
        session_id, version = self._parse_header(header)
        records: list[dict] = []
        errors: list[str] = []
        encoding = self._detect_encoding(file_path)
        with open(file_path, "r", encoding=encoding, errors="replace") as file:
            data_section = self._extract_data_section(file.read())
        raw_records = [
            record.strip()
            for record in data_section.split("#|")
            if record.strip() and "OUT_END" not in record and len(record.strip()) > 5
        ]
        for index, raw in enumerate(raw_records, start=1):
            fields = [field.rstrip("|").strip() for field in raw.split("^|")]
            fields = self._normalize_fields(fields)
            record = self._map_fields_to_names(fields)
            error = None if len(fields) == len(PTC_DB_FIELDS) else f"expected {len(PTC_DB_FIELDS)} fields, found {len(fields)}"
            records.append(record)
            if error:
                errors.append(f"record {index}: {error}")
        return PTCDBParseResult(
            session_id=session_id,
            version=version,
            total_records=len(records),
            records=records,
            parse_errors=errors,
        )

    def iter_records(self, file_path: str) -> Iterator[dict]:
        for record_text in self.iter_record_text(file_path):
            record, _ = self._map_record(record_text)
            yield record

    def iter_record_text(self, file_path: str, chunk_size: int = 1024 * 1024) -> Iterator[str]:
        encoding = self._detect_encoding(file_path)
        with open(file_path, "r", encoding=encoding, errors="replace") as file:
            content = file.read()
        data_section = self._extract_data_section(content)
        for raw in data_section.split("#|"):
            record_text = raw.strip()
            if record_text and "OUT_END" not in record_text and len(record_text) > 5:
                yield record_text

    def _map_record(self, record_text: str) -> tuple[dict, str | None]:
        fields = [field.rstrip("|").strip() for field in record_text.split("^|")]
        fields = self._normalize_fields(fields)
        record = self._map_fields_to_names(fields)
        if len(fields) != len(PTC_DB_FIELDS):
            return record, f"expected {len(PTC_DB_FIELDS)} fields, found {len(fields)}"
        return record, None

    def _extract_data_section(self, content: str) -> str:
        """Extract only the records between OUT_START and OUT_END."""
        out_start_idx = content.find("OUT_START")
        if out_start_idx == -1:
            raise ValueError("OUT_START marker not found")
        at_idx = content.find("@|", out_start_idx)
        if at_idx == -1:
            raise ValueError("Malformed OUT_START marker")
        data_start = at_idx + 2
        out_end_idx = content.find("#|OUT_END")
        if out_end_idx == -1:
            out_end_idx = content.find("OUT_END")
        if out_end_idx == -1:
            raise ValueError("OUT_END marker not found")
        return content[data_start:out_end_idx]

    def _map_fields_to_names(self, fields: list[str]) -> dict:
        return {name: fields[index] if index < len(fields) else None for index, name in FIELD_MAP.items()}

    def _normalize_fields(self, fields: list[str]) -> list[str]:
        if len(fields) == len(PTC_DB_FIELDS) + 1 and fields[56:59]:
            return fields[:50] + fields[51:]
        return fields

    def _read_header(self, file_path: str) -> str:
        encoding = self._detect_encoding(file_path)
        with open(file_path, "r", encoding=encoding, errors="replace") as file:
            return file.read(256)

    def _parse_header(self, header: str) -> tuple[str, str]:
        match = re.match(r"DBSTART\|([^|]+)\|([^|]+)\|", header)
        if not match:
            raise ValueError("PTC_DB file must start with DBSTART|{uuid}|{version}|")
        return match.group(1), match.group(2)

    def _detect_encoding(self, file_path: str) -> str:
        with open(file_path, "rb") as file:
            sample = file.read(8192)
        try:
            sample.decode("utf-8")
            return "utf-8"
        except UnicodeDecodeError:
            try:
                import chardet

                result = chardet.detect(sample)
                return result.get("encoding") or "latin-1"
            except ImportError:
                return "latin-1"
