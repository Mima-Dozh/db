"""Каталог мероприятий и запись текущего пользователя."""

from fastapi import HTTPException

from ...common.database import connect
from ...common.queries import load_sql


def list_events(limit, offset):
    with connect() as conn:
        row = conn.execute(
            load_sql("api/conferences/catalog"), (limit, offset)
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row["catalog"]


def signup(conference_id):
    with connect() as conn:
        row = conn.execute(
            load_sql("api/conferences/signup"), (conference_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row["signup"]
