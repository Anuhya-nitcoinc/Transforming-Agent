from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass

from app.services.mapping.ai_mapper import FieldMapping
from app.services.schema.schema_discovery import SchemaResult


@dataclass(slots=True)
class TransformResult:
    success: bool
    records_processed: int
    records_failed: int
    output_file_path: str
    errors: list[str]

    def to_dict(self) -> dict:
        return asdict(self)


class BaseFormatHandler(ABC):
    @abstractmethod
    def transform(
        self,
        source_file_path: str,
        target_file_path: str,
        mappings: list[FieldMapping],
        source_schema: SchemaResult,
        target_schema: SchemaResult,
        options: dict,
    ) -> TransformResult:
        raise NotImplementedError
