from __future__ import annotations

import os
import shutil
import sys

from dotenv import load_dotenv


def reset_execution(execution_id: str) -> None:
    load_dotenv()
    database_url = os.getenv("DATABASE_URL", "").replace("postgresql+asyncpg://", "postgresql://")
    if not database_url:
        print("DATABASE_URL is not configured")
        sys.exit(1)

    try:
        import psycopg2
    except ImportError:
        print("psycopg2 not installed. Install with:")
        print("  pip install psycopg2-binary")
        sys.exit(1)

    try:
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        print(f"Resetting execution: {execution_id}")

        cur.execute("SELECT file_path FROM transformation_executions WHERE id = %s", (execution_id,))
        row = cur.fetchone()
        source_path = row[0] if row else None

        for table in ("transformation_logs", "mapping_repository", "dead_letter_queue", "target_templates"):
            if _has_column(cur, table, "execution_id"):
                cur.execute(f"DELETE FROM {table} WHERE execution_id = %s", (execution_id,))
                print(f"  Deleted from {table}: {cur.rowcount} rows")
            elif table == "target_templates" and source_path:
                cur.execute(
                    "DELETE FROM target_templates WHERE sample_file_path = %s AND template_type = 'discovered'",
                    (source_path,),
                )
                print(f"  Deleted discovered templates: {cur.rowcount} rows")

        cur.execute("DELETE FROM transformation_executions WHERE id = %s", (execution_id,))
        print(f"  Deleted execution record: {cur.rowcount} rows")

        conn.commit()
        cur.close()
        conn.close()

        output_dir = os.path.join("output_files", execution_id)
        if os.path.exists(output_dir):
            shutil.rmtree(output_dir)
            print(f"  Deleted output folder: {output_dir}")

        print(f"Execution {execution_id} reset successfully.")
        print("Re-upload the file to reprocess with latest fixes.")
    except Exception as exc:
        print(f"Error: {exc}")
        sys.exit(1)


def _has_column(cur, table: str, column: str) -> bool:
    cur.execute(
        """
        SELECT 1
        FROM information_schema.columns
        WHERE table_name = %s AND column_name = %s
        """,
        (table, column),
    )
    return cur.fetchone() is not None


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python scripts/reset_execution.py <execution_id>")
        sys.exit(1)
    reset_execution(sys.argv[1])
