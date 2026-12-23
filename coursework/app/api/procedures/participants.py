"""Operations for participants, called by API views."""

from psycopg.types.json import Jsonb
from pydantic import ValidationError

from ...common.database import connect
from ...common.queries import load_sql
from ..schemas import Batch, Participant
from .crud import create_row, delete_row, list_rows, read_row, update_row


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
    return list_rows(
        "participants",
        Participant,
        ["participant_id"],
        q,
        sort,
        descending,
        limit,
        offset,
    )


def create_participant(payload: Participant):
    return create_row("participants", payload)


def get_participant(key: str):
    return read_row("participants", ["participant_id"], key)


def update_participant(key: str, payload: Participant):
    return update_row("participants", ["participant_id"], key, payload)


def delete_participant(key: str):
    return delete_row("participants", ["participant_id"], key)
