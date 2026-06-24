from __future__ import annotations

import zipfile


class XLSXDetector:
    def detect(self, file_path: str) -> bool:
        with open(file_path, "rb") as file:
            if file.read(4) != b"PK\x03\x04":
                return False
        try:
            with zipfile.ZipFile(file_path) as archive:
                return any(name.startswith("xl/") for name in archive.namelist())
        except zipfile.BadZipFile:
            return False
