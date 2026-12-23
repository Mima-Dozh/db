"""Operations for business, called by API views."""

from typing import Optional

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from ...common.database import connect
from ...common.queries import load_sql
from ..schemas import Cancellation, Capacity, Confirmation, Program, Registration


def register(payload: Registration):
    with connect() as conn:
        conn.execute(
            load_sql("api/business/register"),
            (payload.conference_id, payload.participant_id),
        )
    return {"status": "registered", **payload.model_dump()}


def registrations(
    conference_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
):
    if status not in (None, "registered", "confirmed", "cancelled"):
        raise HTTPException(422, "Неизвестный статус")
    with connect() as conn:
        return conn.execute(
            load_sql("api/business/list_registrations"),
            (conference_id, conference_id, status, status, limit, offset),
        ).fetchall()


def confirm(cid: int, pid: int, payload: Confirmation):
    with connect() as conn:
        result = conn.execute(
            load_sql("api/business/confirm"),
            (cid, pid, payload.amount),
        ).fetchone()
    return result


def cancel(cid: int, pid: int, payload: Cancellation):
    with connect() as conn:
        conn.execute(load_sql("api/business/cancel"), (cid, pid, payload.reason))
    return {"status": "cancelled"}


def capacity(cid: int, payload: Capacity):
    with connect() as conn:
        conn.execute(load_sql("api/business/set_capacity"), (cid, payload.capacity))
    return payload.model_dump()


def program(payload: Program):
    with connect() as conn:
        row = conn.execute(
            load_sql("api/business/create_program"),
            (
                Jsonb(payload.section.model_dump(mode="json")),
                Jsonb([talk.model_dump(mode="json") for talk in payload.talks]),
            ),
        ).fetchone()
    return row["program"]
