"""Operations for reports, called by API views."""

from fastapi import HTTPException
from psycopg import sql

from ...common.database import connect
from ...common.queries import SQL_ROOT, load_sql

REPORTS = {path.stem for path in (SQL_ROOT / "reports").glob("*.sql")}


def reports():
    return sorted(REPORTS)


def report(name: str, limit: int = 100, offset: int = 0):
    if name not in REPORTS:
        raise HTTPException(404, "Отчёт не найден")
    query = load_sql(f"reports/{name}")
    statement = sql.SQL(load_sql("api/reports/paginate")).format(query=sql.SQL(query))
    with connect() as conn:
        return conn.execute(statement, (limit, offset)).fetchall()


def refresh():
    with connect() as conn:
        conn.execute(load_sql("api/reports/refresh_sales"))
    return {"refreshed": True}


def sales(limit: int = 100, offset: int = 0):
    with connect() as conn:
        return conn.execute(
            load_sql("api/reports/list_sales"),
            (limit, offset),
        ).fetchall()


def finance(entity, limit, offset):
    with connect() as conn:
        return conn.execute(
            load_sql(f"api/reports/{entity}"), (limit, offset)
        ).fetchall()
