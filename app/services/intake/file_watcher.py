from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

from app.utils.logger import get_correlation_id, get_logger, set_correlation_id

logger = get_logger(__name__)


class FileWatcher:
    ignored_suffixes = {".tmp", ".part"}

    def watch(self, folder_path: str, callback: Callable[[str], None]) -> None:
        try:
            from watchdog.events import FileSystemEventHandler
            from watchdog.observers import Observer
        except ImportError as exc:
            raise RuntimeError("watchdog is required for folder intake watching") from exc

        class Handler(FileSystemEventHandler):
            def on_created(self, event) -> None:
                if event.is_directory:
                    return
                path = Path(event.src_path)
                if self._ignored(path):
                    return
                set_correlation_id()
                self._wait_until_stable(path)
                logger.info(
                    "New file detected",
                    extra={"file_path": str(path), "correlation_id": get_correlation_id()},
                )
                callback(str(path))

            def _ignored(self, path: Path) -> bool:
                return path.name.startswith(".") or path.suffix.lower() in FileWatcher.ignored_suffixes

            def _wait_until_stable(self, path: Path) -> None:
                previous_size = -1
                while True:
                    time.sleep(2)
                    current_size = path.stat().st_size
                    if current_size == previous_size:
                        return
                    previous_size = current_size

        observer = Observer()
        observer.schedule(Handler(), folder_path, recursive=True)
        observer.start()
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            observer.stop()
        observer.join()
