"""Create and remove a private test database and role; never use the live dataset."""

import json
import os
import secrets
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg
from migrate import migrate
from provision import provision
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from query_files import load_sql
from seed import seed

ROOT = Path(__file__).resolve().parents[1]


def main():
    base = os.environ.get("ADMIN_DATABASE_URL", "dbname=postgres")
    params = conninfo_to_dict(base)
    name = "conference_test_" + uuid.uuid4().hex[:12]
    role = name + "_app"
    env = os.environ.copy()
    env["ADMIN_DATABASE_URL"] = make_conninfo(**{**params, "dbname": name})
    env["DATABASE_URL"] = make_conninfo(**{**params, "dbname": name})
    env["APP_DB_USER"] = role
    env["APP_DB_PASSWORD"] = secrets.token_urlsafe(32)
    with psycopg.connect(base, autocommit=True) as admin:
        admin.execute(
            sql.SQL(load_sql("maintenance/verify/create_database")).format(
                sql.Identifier(name)
            )
        )
        try:
            os.environ.update(env)
            migrate(through="001_labs.sql")

            def snapshot():
                with psycopg.connect(env["ADMIN_DATABASE_URL"]) as c:
                    rows = {}
                    for table in (
                        "conferences",
                        "rooms",
                        "participants",
                        "registrations",
                        "sections",
                        "talks",
                    ):
                        added_columns = ["fee_due", "organization_id", "owner_id"]
                        if table == "registrations":
                            added_columns.append("user_id")
                        if table == "conferences":
                            added_columns += [
                                "start_time",
                                "end_time",
                                "description",
                                "venue_address",
                            ]
                        rows[table] = c.execute(
                            sql.SQL(load_sql("maintenance/verify/snapshot")).format(
                                sql.Identifier(table)
                            ),
                            (added_columns,),
                        ).fetchall()
                    return rows

            original = snapshot()
            migrate()
            assert original == snapshot(), "Migration changed legacy data"
            with psycopg.connect(env["ADMIN_DATABASE_URL"]) as c:
                assert (
                    c.execute(
                        load_sql("maintenance/verify/count_assigned_organizations")
                    ).fetchone()[0]
                    == 0
                ), "Migration assigned an invented organizer"
                assert (
                    c.execute(
                        load_sql("maintenance/verify/count_assigned_owners")
                    ).fetchone()[0]
                    == 0
                ), "Migration assigned a legacy conference to a new account"
            (ROOT / "results").mkdir(exist_ok=True)
            (ROOT / "results/migration_check.json").write_text(
                json.dumps(
                    {
                        "unchanged": True,
                        "tables": {k: len(v) for k, v in original.items()},
                    },
                    indent=2,
                )
            )
            migrate()  # repeat must do nothing
            provision()
            seed()
            print("Migration: all original rows in six tables preserved; repeat passed")
            result = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "-s", "tests"],
                cwd=ROOT,
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
            (ROOT / "results").mkdir(exist_ok=True)
            (ROOT / "results/test_results.txt").write_text(result.stdout)
            print(result.stdout)
            if result.returncode == 0 and "--serve" in sys.argv:
                # Browser checks use this disposable database; Ctrl+C removes it.
                subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "uvicorn",
                        "app.main:app",
                        "--host",
                        "0.0.0.0",
                        "--port",
                        "8765",
                    ],
                    cwd=ROOT,
                    env=env,
                )
            return result.returncode
        finally:
            admin.execute(
                sql.SQL(load_sql("maintenance/verify/drop_database")).format(
                    sql.Identifier(name)
                )
            )
            admin.execute(
                sql.SQL(load_sql("maintenance/verify/drop_role")).format(
                    sql.Identifier(role)
                )
            )


if __name__ == "__main__":
    sys.exit(main())
