from __future__ import annotations

import asyncio
import os
from pathlib import Path

import asyncpg
from dotenv import load_dotenv


def _database_url() -> str:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    url = os.environ["DATABASE_URL"]
    return url.replace("postgresql+asyncpg://", "postgresql://", 1)


async def main() -> None:
    conn = await asyncpg.connect(_database_url())
    try:
        deleted_mappings = await conn.execute(
            """
            DELETE FROM mapping_repository
            WHERE source_field LIKE 'kb_source_%'
               OR target_field LIKE 'kb_target_%'
            """
        )
        deleted_executions = await conn.execute(
            """
            DELETE FROM transformation_executions
            WHERE file_name IS NULL OR file_name = ''
            """
        )
        mapping_count = int(deleted_mappings.split()[-1])
        execution_count = int(deleted_executions.split()[-1])
        print(f"Deleted placeholder mappings: {mapping_count}")
        print(f"Deleted empty executions: {execution_count}")
        print("Database cleaned successfully")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
