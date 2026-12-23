"""Operations for business, called by API views."""

from typing import Optional

from fastapi import HTTPException

from ...common.database import connect, insert
from ...common.queries import load_sql
from ..schemas import Cancellation, Capacity, Confirmation, Program, Registration


def require_conference(conn, cid):
    conference = conn.execute(
        load_sql("queries/business/find_conference"), (cid,)
    ).fetchone()
    if conference is None:
        raise HTTPException(404, "Конференция не найдена")


def require_registration(conn, cid, pid):
    require_conference(conn, cid)
    registration = conn.execute(
        load_sql("queries/business/find_registration"),
        (cid, pid),
    ).fetchone()
    if registration is None:
        raise HTTPException(404, "Регистрация не найдена")


def register(payload: Registration):
    with connect() as conn:
        require_conference(conn, payload.conference_id)
        participant = conn.execute(
            load_sql("queries/business/find_participant"),
            (payload.participant_id,),
        ).fetchone()
        if participant is None:
            raise HTTPException(404, "Участник не найден")
        conn.execute(
            load_sql("queries/business/register"),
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
            load_sql("queries/business/list_registrations"),
            (conference_id, conference_id, status, status, limit, offset),
        ).fetchall()


def confirm(cid: int, pid: int, payload: Confirmation):
    with connect() as conn:
        require_registration(conn, cid, pid)
        result = conn.execute(
            load_sql("queries/business/confirm"),
            (cid, pid, payload.amount),
        ).fetchone()
    return result


def cancel(cid: int, pid: int, payload: Cancellation):
    with connect() as conn:
        require_registration(conn, cid, pid)
        conn.execute(load_sql("queries/business/cancel"), (cid, pid, payload.reason))
    return {"status": "cancelled"}


def capacity(cid: int, payload: Capacity):
    with connect() as conn:
        require_conference(conn, cid)
        conn.execute(load_sql("queries/business/set_capacity"), (cid, payload.capacity))
    return payload.model_dump()


def program(payload: Program):
    with connect() as conn:
        section = insert(conn, "sections", payload.section.model_dump())
        talks = []
        for talk in payload.talks:
            if (talk.conference_id, talk.section_no) != (
                payload.section.conference_id,
                payload.section.section_no,
            ):
                raise HTTPException(422, "Доклад относится к другой секции")
            talks.append(insert(conn, "talks", talk.model_dump()))
    return {"section": section, "talks": talks}
