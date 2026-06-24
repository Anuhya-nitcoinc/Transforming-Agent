from __future__ import annotations

import csv
import hashlib
from dataclasses import asdict, dataclass
from pathlib import Path
from uuid import UUID

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.log import TransformationLog
from app.services.schema.schema_discovery import SchemaResult


@dataclass(slots=True)
class OutputResult:
    output_file_path: str
    records_written: int
    checksum_md5: str

    def to_dict(self) -> dict:
        return asdict(self)


class OutputGenerator:
    async def generate(
        self,
        execution_id: str,
        transformed_data: list[dict],
        target_format: str,
        target_schema: SchemaResult,
        options: dict | None = None,
    ) -> OutputResult:
        output_dir = Path(settings.output_folder) / str(execution_id)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / "output.csv"
        fields = sorted(target_schema.fields, key=lambda field: field.position)
        headers = [field.name for field in fields]
        with output_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=headers, delimiter=",", extrasaction="ignore")
            writer.writeheader()
            for record in transformed_data:
                writer.writerow({header: "" if record.get(header) is None else record.get(header, "") for header in headers})
        result = OutputResult(str(output_path), len(transformed_data), self._md5(output_path))
        async with AsyncSessionLocal() as session:
            session.add(
                TransformationLog(
                    execution_id=UUID(str(execution_id)),
                    event="output_generated",
                    details=result.to_dict(),
                    level="INFO",
                )
            )
            await session.commit()
        return result

    def _md5(self, path: Path) -> str:
        digest = hashlib.md5()
        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
