from __future__ import annotations

import csv
from dataclasses import dataclass
from itertools import islice


@dataclass(slots=True)
class CSVDetectionResult:
    delimiter: str
    has_header: bool
    row_count: int
    column_count: int
    confidence: float


class CSVDetector:
    candidate_delimiters = ["|", "\t", ";", "^", "~", ","]

    def detect(self, file_path: str, encoding: str) -> CSVDetectionResult | None:
        with open(file_path, "r", encoding=encoding, errors="replace", newline="") as file:
            sample = file.read(8192)
        if not sample.strip():
            return None

        sniffer_result = self._detect_with_sniffer(sample)
        heuristic_result = self._detect_with_heuristics(sample)
        result = heuristic_result or sniffer_result
        if not result:
            return None

        row_count = self._count_rows(file_path, encoding, result.delimiter)
        result.row_count = row_count
        return result

    def _detect_with_sniffer(self, sample: str) -> CSVDetectionResult | None:
        try:
            dialect = csv.Sniffer().sniff(sample)
            delimiter = dialect.delimiter
            rows = self._sample_rows(sample, delimiter)
            if len(rows) < 2:
                return None
            widths = [len(row) for row in rows if len(row) > 1]
            if not widths:
                return None
            confidence = self._width_confidence(widths)
            return CSVDetectionResult(
                delimiter=delimiter,
                has_header=self._has_header(sample),
                row_count=0,
                column_count=max(set(widths), key=widths.count),
                confidence=confidence,
            )
        except csv.Error:
            return None

    def _detect_with_heuristics(self, sample: str) -> CSVDetectionResult | None:
        lines = [line for line in sample.splitlines() if line.strip()]
        if len(lines) < 2:
            return None

        candidates = list(dict.fromkeys(self.candidate_delimiters + self._characters_seen(lines)))
        best: CSVDetectionResult | None = None
        for delimiter in candidates:
            counts = [line.count(delimiter) for line in lines[:50]]
            positive = [count for count in counts if count > 0]
            if len(positive) < 2:
                continue
            common_count = max(set(positive), key=positive.count)
            consistency = positive.count(common_count) / len(lines[:50])
            if common_count < 1 or consistency < 0.6:
                continue
            column_count = common_count + 1
            confidence = min(0.98, consistency * (0.75 + min(common_count, 10) / 40))
            candidate = CSVDetectionResult(
                delimiter=delimiter,
                has_header=self._has_header(sample),
                row_count=0,
                column_count=column_count,
                confidence=confidence,
            )
            if best is None or candidate.confidence > best.confidence:
                best = candidate
        return best

    def _sample_rows(self, sample: str, delimiter: str) -> list[list[str]]:
        reader = csv.reader(sample.splitlines(), delimiter=delimiter)
        return list(islice(reader, 50))

    def _count_rows(self, file_path: str, encoding: str, delimiter: str) -> int:
        with open(file_path, "r", encoding=encoding, errors="replace", newline="") as file:
            return sum(1 for _ in csv.reader(file, delimiter=delimiter))

    def _has_header(self, sample: str) -> bool:
        try:
            return csv.Sniffer().has_header(sample)
        except csv.Error:
            return False

    def _width_confidence(self, widths: list[int]) -> float:
        common_width = max(set(widths), key=widths.count)
        return widths.count(common_width) / len(widths)

    def _characters_seen(self, lines: list[str]) -> list[str]:
        ignored = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 _.-:/@")
        chars: list[str] = []
        for line in lines[:20]:
            for char in line:
                if char not in ignored and char not in "\r\n\"'":
                    chars.append(char)
        return chars
