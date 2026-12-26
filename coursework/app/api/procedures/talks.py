"""Operations for talks, called by API views."""

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from psycopg import sql

from ...common.database import connect
from ...common.queries import load_sql
from ..schemas import Talk
from ..schemas.patch import TalkPatch


def _parse_key(key: str):
    try:
        values = [int(part) for part in key.split(":")]
        if len(values) != 1 or min(values) < 1:
            raise ValueError()
    except ValueError:
        raise HTTPException(
            422, "Ключ: положительный ID; для секции conference_id:section_no"
        )
    return {f"key_{column}": value for column, value in zip(["talk_id"], values)}


def list_talks(
    q: str = "",
    sort: str = "talk_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    if sort not in list(Talk.model_fields) + ["talk_id"]:
        raise HTTPException(422, "Неизвестное поле сортировки")
    order_columns = [sort] + [column for column in ["talk_id"] if column != sort]
    direction = sql.SQL("DESC" if descending else "ASC")
    order_by = sql.SQL(", ").join(
        sql.SQL("{} {}").format(sql.Identifier(column), direction)
        for column in order_columns
    )
    statement = sql.SQL(load_sql("api/talks/list")).format(order_by=order_by)
    with connect() as conn:
        row = conn.execute(
            statement, {"q": q, "limit": limit, "offset": offset}
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def create_talk(payload: Talk):
    with connect() as conn:
        row = conn.execute(
            load_sql("api/talks/insert"), payload.model_dump()
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def get_talk(key: str):
    parameters = _parse_key(key)
    with connect() as conn:
        row = conn.execute(load_sql("api/talks/read"), parameters).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def update_talk(key: str, payload: Talk):
    key_parameters = _parse_key(key)
    data = payload.model_dump()
    for column in ["talk_id"]:
        if column in data and data[column] != key_parameters[f"key_{column}"]:
            raise HTTPException(422, "Изменение первичного ключа запрещено")
    with connect() as conn:
        row = conn.execute(
            load_sql("api/talks/update"), data | key_parameters
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def delete_talk(key: str):
    parameters = _parse_key(key)
    with connect() as conn:
        row = conn.execute(load_sql("api/talks/delete"), parameters).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return {"deleted": row}


def patch_talk(key: str, payload: TalkPatch):
    parameters = _parse_key(key)
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(422, "Передайте хотя бы одно поле")
    with connect() as conn:
        current = conn.execute(load_sql("api/talks/lock"), parameters).fetchone()
        if current is None:
            raise HTTPException(404, "Объект не найден")
        values = {field: current[field] for field in Talk.model_fields}
        try:
            data = Talk.model_validate(values | changes).model_dump()
        except ValidationError as exc:
            raise RequestValidationError([
                {**error, "loc": ("body", *error["loc"])}
                for error in exc.errors()
            ]) from exc
        row = conn.execute(
            load_sql("api/talks/update"), data | parameters
        ).fetchone()
    return row
