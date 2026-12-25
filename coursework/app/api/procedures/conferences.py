"""Operations for conferences, called by API views."""

from fastapi import HTTPException
from psycopg import sql

from ...common.database import connect
from ...common.queries import load_sql
from ..schemas import Conference


def _parse_key(key: str):
    try:
        values = [int(part) for part in key.split(":")]
        if len(values) != 1 or min(values) < 1:
            raise ValueError()
    except ValueError:
        raise HTTPException(
            422, "Ключ: положительный ID; для секции conference_id:section_no"
        )
    return {f"key_{column}": value for column, value in zip(["conference_id"], values)}


def list_conferences(
    q: str = "",
    sort: str = "conference_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    if sort not in list(Conference.model_fields) + ["conference_id"]:
        raise HTTPException(422, "Неизвестное поле сортировки")
    order_columns = [sort] + [column for column in ["conference_id"] if column != sort]
    direction = sql.SQL("DESC" if descending else "ASC")
    order_by = sql.SQL(", ").join(
        sql.SQL("{} {}").format(sql.Identifier(column), direction)
        for column in order_columns
    )
    statement = sql.SQL(load_sql("api/conferences/list")).format(order_by=order_by)
    with connect() as conn:
        row = conn.execute(
            statement, {"q": q, "limit": limit, "offset": offset}
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def create_conference(payload: Conference):
    with connect() as conn:
        row = conn.execute(
            load_sql("api/conferences/insert"), payload.model_dump()
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def get_conference(key: str):
    parameters = _parse_key(key)
    with connect() as conn:
        row = conn.execute(load_sql("api/conferences/read"), parameters).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def update_conference(key: str, payload: Conference):
    key_parameters = _parse_key(key)
    data = payload.model_dump()
    for column in ["conference_id"]:
        if column in data and data[column] != key_parameters[f"key_{column}"]:
            raise HTTPException(422, "Изменение первичного ключа запрещено")
    with connect() as conn:
        row = conn.execute(
            load_sql("api/conferences/update"), data | key_parameters
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def delete_conference(key: str):
    parameters = _parse_key(key)
    with connect() as conn:
        row = conn.execute(load_sql("api/conferences/delete"), parameters).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return {"deleted": row}
