"""Operations for participants, called by API views."""

from fastapi import HTTPException
from psycopg import sql
from psycopg.types.json import Jsonb
from pydantic import ValidationError

from ...common.database import connect
from ...common.queries import load_sql
from ..schemas import Batch, Participant


def _parse_key(key: str):
    try:
        values = [int(part) for part in key.split(":")]
        if len(values) != 1 or min(values) < 1:
            raise ValueError()
    except ValueError:
        raise HTTPException(
            422, "Ключ: положительный ID; для секции conference_id:section_no"
        )
    return {f"key_{column}": value for column, value in zip(["participant_id"], values)}


def batch_import(payload: Batch):
    rows = []
    for number, row in enumerate(payload.rows, 1):
        try:
            participant = Participant.model_validate(row)
            rows.append({"row": number, "participant": participant.model_dump()})
        except ValidationError:
            rows.append({"row": number, "error": "validation"})
    with connect() as conn:
        result = conn.execute(
            load_sql("api/participants/import"), (Jsonb(rows),)
        ).fetchone()
    return result["result"]


def list_participants(
    q: str = "",
    sort: str = "participant_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    if sort not in list(Participant.model_fields) + ["participant_id"]:
        raise HTTPException(422, "Неизвестное поле сортировки")
    order_columns = [sort] + [column for column in ["participant_id"] if column != sort]
    direction = sql.SQL("DESC" if descending else "ASC")
    order_by = sql.SQL(", ").join(
        sql.SQL("{} {}").format(sql.Identifier(column), direction)
        for column in order_columns
    )
    statement = sql.SQL(load_sql("api/participants/list")).format(order_by=order_by)
    with connect() as conn:
        row = conn.execute(
            statement, {"q": q, "limit": limit, "offset": offset}
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def create_participant(payload: Participant):
    with connect() as conn:
        row = conn.execute(
            load_sql("api/participants/insert"), payload.model_dump()
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def get_participant(key: str):
    parameters = _parse_key(key)
    with connect() as conn:
        row = conn.execute(load_sql("api/participants/read"), parameters).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def update_participant(key: str, payload: Participant):
    key_parameters = _parse_key(key)
    data = payload.model_dump()
    for column in ["participant_id"]:
        if column in data and data[column] != key_parameters[f"key_{column}"]:
            raise HTTPException(422, "Изменение первичного ключа запрещено")
    with connect() as conn:
        row = conn.execute(
            load_sql("api/participants/update"), data | key_parameters
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def delete_participant(key: str):
    parameters = _parse_key(key)
    with connect() as conn:
        row = conn.execute(load_sql("api/participants/delete"), parameters).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return {"deleted": row}
