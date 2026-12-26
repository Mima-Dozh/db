"""Versioned migrations. ADMIN_DATABASE_URL must point to a dedicated database."""

import hashlib
import os
from pathlib import Path

import psycopg
from migration_sql import compatible_checksums, load_functions, load_migration
from query_files import load_sql

ROOT = Path(__file__).resolve().parents[1]


def migrate(dsn=None, through=None):
    functions = load_functions(ROOT / "sql/functions")
    with psycopg.connect(dsn or os.environ["ADMIN_DATABASE_URL"]) as conn:
        conn.execute(load_sql("maintenance/migrate/lock"))
        conn.execute(load_sql("maintenance/migrate/create_history"))
        for path in sorted((ROOT / "sql/migrations").glob("*.sql")):
            if through and path.name > through:
                continue
            source = load_migration(path, functions)
            digest = hashlib.sha256(source).hexdigest()
            row = conn.execute(
                load_sql("maintenance/migrate/find_version"), (path.name,)
            ).fetchone()
            if row:
                if row[0] not in compatible_checksums(path, source):
                    raise RuntimeError("Applied migration was changed: " + path.name)
                continue
            conn.execute(source.decode("utf-8"))
            conn.execute(
                load_sql("maintenance/migrate/record_version"), (path.name, digest)
            )
            print("Applied", path.name)


if __name__ == "__main__":
    migrate()
