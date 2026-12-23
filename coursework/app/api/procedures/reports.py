"""Operations for reports, called by API views."""

from pathlib import Path

from fastapi import HTTPException
from psycopg import sql

from ...common.database import connect
from ...common.queries import load_sql

ROOT = Path(__file__).resolve().parents[3]
REPORTS = {p.stem: p for p in (ROOT / "sql/reports").glob("*.sql")}


def reports():
    return sorted(REPORTS)


def report(name: str, limit: int = 100, offset: int = 0):
    if name not in REPORTS:
        raise HTTPException(404, "Отчёт не найден")
    query = load_sql(f"reports/{name}")
    statement = sql.SQL(load_sql("queries/reports/paginate")).format(
        query=sql.SQL(query)
    )
    with connect() as conn:
        return conn.execute(statement, (limit, offset)).fetchall()


def refresh():
    with connect() as conn:
        conn.execute(load_sql("queries/reports/refresh_sales"))
    return {"refreshed": True}


def sales(limit: int = 100, offset: int = 0):
    with connect() as conn:
        return conn.execute(
            load_sql("queries/reports/list_sales"),
            (limit, offset),
        ).fetchall()
