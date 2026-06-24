from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from app.services.detection.csv_detector import CSVDetector
from app.services.detection.edi_detector import EDIDetector
from app.services.detection.fixed_width_detector import FixedWidthDetector
from app.services.detection.json_detector import JSONDetector
from app.services.detection.ptc_db_detector import PTCDBDetector
from app.services.detection.sqlite_detector import SQLiteDetector
from app.services.detection.xlsx_detector import XLSXDetector
from app.services.detection.xml_detector import XMLDetector


@dataclass(slots=True)
class DetectionResult:
    format_type: str
    delimiter: str | None
    encoding: str
    file_size_bytes: int
    confidence: float
    metadata: dict

    def to_dict(self) -> dict:
        return asdict(self)


class FormatDetector:
    def __init__(self) -> None:
        self.csv_detector = CSVDetector()
        self.ptc_detector = PTCDBDetector()
        self.sqlite_detector = SQLiteDetector()
        self.xlsx_detector = XLSXDetector()
        self.edi_detector = EDIDetector()
        self.xml_detector = XMLDetector()
        self.json_detector = JSONDetector()
        self.fixed_width_detector = FixedWidthDetector()

    def detect(self, file_path: str) -> DetectionResult:
        path = Path(file_path)
        file_size = path.stat().st_size
        sample_bytes = self._read_sample(file_path)
        encoding = self._detect_encoding(sample_bytes)
        sample_text = sample_bytes.decode(encoding, errors="replace")

        if sample_text.startswith("DBSTART|"):
            return DetectionResult("ptc_db", None, encoding, file_size, 1.0, {"signature": "DBSTART"})

        if sample_bytes.startswith(SQLiteDetector.magic):
            return DetectionResult("sqlite", None, encoding, file_size, 1.0, {"signature": "SQLite format 3"})

        if sample_bytes.startswith(b"PK\x03\x04") and self.xlsx_detector.detect(file_path):
            return DetectionResult("xlsx", None, encoding, file_size, 0.99, {"signature": "zip_xlsx"})

        if self.edi_detector.detect(sample_text):
            return DetectionResult("edi", None, encoding, file_size, 0.95, {})

        if self.xml_detector.detect(sample_text):
            return DetectionResult("xml", None, encoding, file_size, 0.95, {})

        if self.json_detector.detect(sample_text):
            return DetectionResult("json", None, encoding, file_size, 0.95, {})

        csv_result = self.csv_detector.detect(file_path, encoding)
        if csv_result and csv_result.confidence >= 0.6:
            return DetectionResult(
                "csv",
                csv_result.delimiter,
                encoding,
                file_size,
                csv_result.confidence,
                {
                    "has_header": csv_result.has_header,
                    "row_count": csv_result.row_count,
                    "column_count": csv_result.column_count,
                },
            )

        if self.fixed_width_detector.detect(sample_text):
            return DetectionResult("fixed_width", None, encoding, file_size, 0.7, {})

        return DetectionResult("unknown", None, encoding, file_size, 0.0, {})

    def _read_sample(self, file_path: str) -> bytes:
        with open(file_path, "rb") as file:
            return file.read(8192)

    def _detect_encoding(self, sample: bytes) -> str:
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
