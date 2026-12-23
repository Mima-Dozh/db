"""Versioned migrations. ADMIN_DATABASE_URL must point to a dedicated database."""

import hashlib
import os
from pathlib import Path

import psycopg
from query_files import load_sql

ROOT = Path(__file__).resolve().parents[1]


def migrate(dsn=None, through=None):
    with psycopg.connect(dsn or os.environ["ADMIN_DATABASE_URL"]) as conn:
        conn.execute(load_sql("maintenance/migrate/lock"))
        conn.execute(load_sql("maintenance/migrate/create_history"))
        for path in sorted((ROOT / "sql/migrations").glob("*.sql")):
            if through and path.name > through:
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            row = conn.execute(
                load_sql("maintenance/migrate/find_version"), (path.name,)
            ).fetchone()
            if row:
                if row[0] != digest:
                    raise RuntimeError("Applied migration was changed: " + path.name)
                continue
            conn.execute(path.read_text())
            conn.execute(
                load_sql("maintenance/migrate/record_version"), (path.name, digest)
            )
            print("Applied", path.name)


if __name__ == "__main__":
    migrate()
