from __future__ import annotations


class FixedWidthDetector:
    def detect(self, sample: str) -> bool:
        lines = [line.rstrip("\r\n") for line in sample.splitlines() if line.strip()]
        if len(lines) < 3:
            return False
        lengths = [len(line) for line in lines[:50]]
        common = max(set(lengths), key=lengths.count)
        return common > 1 and lengths.count(common) / len(lengths) >= 0.9
