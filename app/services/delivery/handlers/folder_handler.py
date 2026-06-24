from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(slots=True)
class DeliveryResult:
    success: bool
    destination_path: str
    error: str | None = None


class FolderHandler:
    async def deliver(self, file_path: str, destination: str, options: dict | None = None) -> DeliveryResult:
        try:
            source = Path(file_path)
            destination_dir = Path(destination)
            destination_dir.mkdir(parents=True, exist_ok=True)
            target = destination_dir / source.name
            if target.exists():
                stamp = datetime.now().strftime("%Y%m%d%H%M%S")
                target = destination_dir / f"{source.stem}_{stamp}{source.suffix}"
            shutil.copy2(source, target)
            return DeliveryResult(self._md5(source) == self._md5(target), str(target), None)
        except Exception as exc:
            return DeliveryResult(False, destination, str(exc))

    def _md5(self, path: Path) -> str:
        digest = hashlib.md5()
        with path.open("rb") as file:
            for chunk in iter(lambda: file.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
