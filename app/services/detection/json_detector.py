from __future__ import annotations

import json


class JSONDetector:
    def detect(self, sample: str) -> bool:
        stripped = sample.lstrip("\ufeff \t\r\n")
        if not stripped.startswith(("{", "[")):
            return False
        try:
            json.loads(stripped)
            return True
        except json.JSONDecodeError:
            return False
