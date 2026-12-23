"""Operations for reports, called by API views."""

from pathlib import Path

from fastapi import HTTPException

from ...common.database import connect

ROOT = Path(__file__).resolve().parents[3]
REPORTS = {p.stem: p for p in (ROOT / "sql/reports").glob("*.sql")}


def reports():
    return sorted(REPORTS)


def report(name: str, limit: int = 100, offset: int = 0):
    if name not in REPORTS:
        raise HTTPException(404, "Отчёт не найден")
    query = REPORTS[name].read_text().strip().rstrip(";")
    with connect() as conn:
        return conn.execute(query + " LIMIT %s OFFSET %s", (limit, offset)).fetchall()


def refresh():
    with connect() as conn:
        conn.execute("SELECT lab1.refresh_sales()")
    return {"refreshed": True}


def sales(limit: int = 100, offset: int = 0):
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM lab1.visible_daily_sales ORDER BY day,conference_id LIMIT %s OFFSET %s",
            (limit, offset),
        ).fetchall()
