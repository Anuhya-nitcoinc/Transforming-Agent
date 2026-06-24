from __future__ import annotations

from typing import Any


class PromptBuilder:
    def build_mapping_prompt(
        self,
        source_fields: list[Any],
        target_fields: list[Any],
        source_format: str,
        target_format: str,
        existing_mappings: list[dict] | None = None,
    ) -> str:
        if isinstance(source_format, list) and isinstance(target_format, str) and isinstance(existing_mappings, str):
            source_format, target_format, existing_mappings = target_format, existing_mappings, source_format

        source_lines = []
        for i, field in enumerate(source_fields):
            field_dict = self._field_to_dict(field)
            name = field_dict.get("name", str(field))
            dtype = field_dict.get("data_type") or field_dict.get("type", "string")
            samples = field_dict.get("sample_values", [])
            sample_str = ", ".join([str(sample) for sample in samples[:3] if sample])
            source_lines.append(
                f"  {i + 1}. {name} ({dtype})" + (f" - samples: {sample_str}" if sample_str else "")
            )
        source_text = "\n".join(source_lines)

        target_dicts = [self._field_to_dict(field) for field in target_fields]
        target_lines = []
        for i, field in enumerate(target_dicts):
            name = field.get("name", "")
            dtype = field.get("type") or field.get("data_type", "string")
            required = "(required)" if field.get("required", not field.get("nullable", True)) else "(optional)"
            desc = field.get("description", "")
            default = field.get("default")
            default_str = f" [default: {default}]" if default is not None else ""
            target_lines.append(
                f"  {i + 1}. {name} ({dtype}) {required}{default_str}" + (f" - {desc}" if desc else "")
            )
        target_text = "\n".join(target_lines)

        existing_text = ""
        if existing_mappings:
            existing_text = "\nPREVIOUSLY APPROVED MAPPINGS (reuse these):\n"
            for mapping in existing_mappings[:10]:
                existing_text += (
                    f"  {mapping.get('source_field')} -> {mapping.get('target_field')} "
                    f"(confidence: {mapping.get('confidence_score') or mapping.get('confidence', 0):.2f})\n"
                )

        return f"""You are a senior data integration specialist.
Map source fields to target fields for a data transformation.

SOURCE FORMAT: {source_format}
SOURCE FIELDS (with sample values from actual data):
{source_text}

TARGET FORMAT: {target_format}
TARGET FIELDS (what the output must contain):
{target_text}
{existing_text}
MAPPING RULES:
1. Every TARGET field must appear in your response exactly once
2. If a target field has a default value shown above, set source_field to null
   and use rule: {{"type": "default", "value": "the shown default value"}}
3. For date fields: detect source format and add conversion rule to YYYYMMDD
   rule: {{"type": "date_format", "from_format": "YYYY-MM-DD HH:MM:SS.f", "to_format": "YYYYMMDD"}}
4. For name splitting (e.g. "TEST ACCOUNT" -> first/last):
   rule: {{"type": "split", "delimiter": " ", "index": 0}} for first name
   rule: {{"type": "split", "delimiter": " ", "index": 1}} for last name
5. Confidence scoring:
   1.0 = exact name match or clear semantic match
   0.9 = very likely correct
   0.8 = likely correct
   0.7 = uncertain but best available match
   below 0.7 = guess - use null source_field with empty default instead
6. NEVER invent source field names - only use fields listed above
7. For target fields where no source field is appropriate:
   set source_field to null and provide a sensible default value

RESPOND WITH ONLY VALID JSON - NO MARKDOWN FENCES, NO EXPLANATION:
{{
  "mappings": [
    {{
      "source_field": "exact_source_field_name_or_null",
      "target_field": "exact_target_field_name",
      "confidence": 0.95,
      "transformation_rule": {{"type": "direct"}},
      "reasoning": "brief explanation"
    }}
  ],
  "overall_confidence": 0.92,
  "unmapped_source_fields": ["field1", "field2"]
}}"""

    def _field_to_dict(self, field: Any) -> dict:
        if hasattr(field, "to_dict"):
            return field.to_dict()
        if isinstance(field, dict):
            return field
        return {
            "name": getattr(field, "name", ""),
            "data_type": getattr(field, "data_type", "string"),
            "position": getattr(field, "position", 0),
            "nullable": getattr(field, "nullable", True),
            "sample_values": getattr(field, "sample_values", []),
        }
