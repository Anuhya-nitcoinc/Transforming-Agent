from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from sqlalchemy import update

from app.database import AsyncSessionLocal
from app.models.execution import TransformationExecution
from app.models.log import TransformationLog
from app.services.mapping.ai_mapper import FieldMapping
from app.services.schema.schema_discovery import SchemaResult
from app.services.transformation.base_handler import TransformResult
from app.services.transformation.handlers.csv_to_csv import CSVToCSVHandler
from app.services.transformation.handlers.csv_to_json import CSVToJSONHandler
from app.services.transformation.handlers.csv_to_xml import CSVToXMLHandler
from app.services.transformation.handlers.edi_to_csv import EDIToCSVHandler
from app.services.transformation.handlers.json_to_csv import JSONToCSVHandler
from app.services.transformation.handlers.json_to_xml import JSONToXMLHandler
from app.services.transformation.handlers.ptc_db_to_csv import PTCDBToCSVHandler
from app.services.transformation.handlers.ptc_db_to_json import PTCDBToJSONHandler
from app.services.transformation.handlers.ptc_db_to_xml import PTCDBToXMLHandler
from app.services.transformation.handlers.sqlite_to_json import SQLiteToJSONHandler
from app.services.transformation.handlers.xlsx_to_csv import XLSXToCSVHandler
from app.services.transformation.handlers.xlsx_to_json import XLSXToJSONHandler
from app.services.transformation.handlers.xml_to_csv import XMLToCSVHandler
from app.services.transformation.handlers.xml_to_json import XMLToJSONHandler


class UnsupportedFormatPairError(RuntimeError):
    pass


class TransformationEngine:
    HANDLER_MAP = {
        ("ptc_db", "json"): PTCDBToJSONHandler,
        ("ptc_db", "csv"): PTCDBToCSVHandler,
        ("ptc_db", "xml"): PTCDBToXMLHandler,
        ("csv", "json"): CSVToJSONHandler,
        ("csv", "xml"): CSVToXMLHandler,
        ("csv", "csv"): CSVToCSVHandler,
        ("json", "csv"): JSONToCSVHandler,
        ("json", "xml"): JSONToXMLHandler,
        ("xml", "json"): XMLToJSONHandler,
        ("xml", "csv"): XMLToCSVHandler,
        ("xlsx", "json"): XLSXToJSONHandler,
        ("xlsx", "csv"): XLSXToCSVHandler,
        ("sqlite", "json"): SQLiteToJSONHandler,
        ("edi", "csv"): EDIToCSVHandler,
    }

    async def transform(
        self,
        execution_id: str,
        source_file_path: str,
        source_format: str,
        target_format: str,
        mappings: list[FieldMapping],
        source_schema: SchemaResult,
        target_schema: SchemaResult,
        output_folder: str,
        options: dict | None = None,
    ) -> TransformResult:
        handler_class = self.HANDLER_MAP.get((source_format, target_format))
        if not handler_class:
            raise UnsupportedFormatPairError(f"Unsupported transformation: {source_format} to {target_format}")

        target_file_path = self._build_output_path(source_file_path, target_format, output_folder)
        result = handler_class().transform(
            source_file_path,
            target_file_path,
            mappings,
            source_schema,
            target_schema,
            options or {},
        )
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(TransformationExecution)
                .where(TransformationExecution.id == UUID(str(execution_id)))
                .values(
                    target_format=target_format,
                    records_processed=result.records_processed,
                    records_failed=result.records_failed,
                    status="completed" if result.success else "failed",
                    completed_at=datetime.now(UTC),
                )
            )
            session.add(
                TransformationLog(
                    execution_id=UUID(str(execution_id)),
                    event="transformation_completed" if result.success else "transformation_failed",
                    details=result.to_dict(),
                    level="INFO" if result.success else "ERROR",
                )
            )
            await session.commit()
        return result

    def _build_output_path(self, source_file_path: str, target_format: str, output_folder: str) -> str:
        timestamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
        source = Path(source_file_path)
        Path(output_folder).mkdir(parents=True, exist_ok=True)
        return str(Path(output_folder) / f"{source.stem}_{timestamp}.{target_format}")
