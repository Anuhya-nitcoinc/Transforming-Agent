from __future__ import annotations

from datetime import datetime
from typing import Any

from app.utils.logger import get_logger

logger = get_logger(__name__)


class FieldTransformer:
    format_map = {
        "YYYY-MM-DD": "%Y-%m-%d",
        "MM/DD/YYYY": "%m/%d/%Y",
        "DD-MM-YYYY": "%d-%m-%Y",
        "YYYY-MM-DD HH:MM:SS.f": "%Y-%m-%d %H:%M:%S.%f",
        "YYYY-MM-DD HH:MM:SS": "%Y-%m-%d %H:%M:%S",
    }

    def transform_value(self, value: Any, rule: dict | None, record: dict | None = None) -> Any:
        rule = rule or {"type": "direct"}
        rule_type = rule.get("type", "direct")
        if rule_type == "direct":
            if value is None:
                return ""
            return str(value).strip()
        if rule_type == "default":
            if value is None or str(value).strip() == "":
                return str(rule.get("value", ""))
            return str(value)
        if rule_type == "date_format":
            return self._date_format(value, rule)
        if rule_type == "current_date":
            fmt = rule.get("format", "YYYYMMDD")
            if fmt == "YYYYMMDD":
                return datetime.now().strftime("%Y%m%d")
            return datetime.now().strftime(fmt)
        if rule_type == "concat":
            record = record or {}
            separator = rule.get("separator", " ")
            return separator.join(str(record.get(field, "")) for field in rule.get("fields", []))
        if rule_type == "split":
            if not value or str(value).strip() == "":
                return ""
            parts = str(value).split(rule.get("delimiter", " "))
            index = int(rule.get("index", 0))
            if index < len(parts):
                return parts[index].strip()
            return parts[-1].strip() if parts else ""
        if rule_type == "uppercase":
            return "" if value is None else str(value).upper()
        if rule_type == "lowercase":
            return "" if value is None else str(value).lower()
        if rule_type == "strip":
            return "" if value is None else str(value).strip()
        if rule_type == "type_cast":
            return self._type_cast(value, rule.get("to_type", "str"))
        if rule_type == "replace":
            return str(value or "").replace(str(rule.get("from", "")), str(rule.get("to", "")))
        if rule_type == "lookup":
            return rule.get("map", {}).get(str(value), value)
        return value

    def _date_format(self, value: Any, rule: dict) -> str:
        if value is None or str(value).strip() == "":
            return ""
        to_format = rule.get("to") or rule.get("to_format") or "YYYYMMDD"
        date_formats = [
            "%Y-%m-%d %H:%M:%S.%f",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
            "%m/%d/%Y",
            "%d-%m-%Y",
            "%Y%m%d",
        ]
        parsed = None
        for from_format in date_formats:
            try:
                parsed = datetime.strptime(str(value).strip(), from_format)
                break
            except ValueError:
                continue
        if parsed is None:
            logger.warning("Could not parse date: %s", value)
            return str(value)
        if to_format == "YYYYMMDD":
            return parsed.strftime("%Y%m%d")
        return parsed.strftime(to_format.replace("YYYY", "%Y").replace("MM", "%m").replace("DD", "%d"))

    def _format(self, value: str) -> str:
        return {"YYYYMMDD": "%Y%m%d", "YYYY-MM-DD": "%Y-%m-%d"}.get(value, value)

    def _type_cast(self, value: Any, to_type: str) -> Any:
        if value in (None, ""):
            return value
        if to_type == "int":
            return int(float(value))
        if to_type == "float":
            return float(value)
        if to_type == "bool":
            return str(value).strip().lower() in {"true", "1", "yes", "y"}
        return str(value)
