from __future__ import annotations

import sqlite3


class SQLiteDetector:
    magic = b"SQLite format 3\x00"

    def detect(self, file_path: str) -> bool:
        with open(file_path, "rb") as file:
            return file.read(len(self.magic)) == self.magic

    def get_tables(self, file_path: str) -> list[str]:
        with sqlite3.connect(f"file:{file_path}?mode=ro", uri=True) as connection:
            rows = connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        return [row[0] for row in rows]

    def get_schema(self, file_path: str, table_name: str) -> list[dict]:
        with sqlite3.connect(f"file:{file_path}?mode=ro", uri=True) as connection:
            rows = connection.execute(f'PRAGMA table_info("{table_name}")').fetchall()
        return [
            {
                "cid": row[0],
                "name": row[1],
                "type": row[2],
                "notnull": bool(row[3]),
                "default_value": row[4],
                "primary_key": bool(row[5]),
            }
            for row in rows
        ]
