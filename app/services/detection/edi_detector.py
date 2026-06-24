from __future__ import annotations


class EDIDetector:
    def detect(self, sample: str) -> bool:
        lines = [line.strip() for line in sample.splitlines() if line.strip()]
        return bool(lines and (lines[0].startswith("ISA") or lines[0].startswith("UNB")))
