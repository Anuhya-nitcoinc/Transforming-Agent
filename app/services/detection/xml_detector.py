from __future__ import annotations

import xml.etree.ElementTree as ET


class XMLDetector:
    def detect(self, sample: str) -> bool:
        stripped = sample.lstrip("\ufeff \t\r\n")
        if not stripped.startswith("<"):
            return False
        try:
            ET.fromstring(stripped)
            return True
        except ET.ParseError:
            return False
