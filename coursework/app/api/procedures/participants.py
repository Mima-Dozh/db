"""Operations for participants, called by API views."""

import psycopg
from pydantic import ValidationError

from ...common.database import connect, insert
from ...common.queries import load_sql
from ..schemas import Batch, Participant
from .crud import delete_row, list_rows, read_row, update_row


def batch_import(payload: Batch):
    accepted = []
    rejected = []
    with connect() as conn:
        # Start the outer transaction; each imported row uses a savepoint.
        conn.execute(load_sql("queries/system/begin_transaction"))
        for i, row in enumerate(payload.rows, 1):
            try:
                value = Participant.model_validate(row)
                with conn.transaction():
                    result = insert(conn, "participants", value.model_dump())
                accepted.append({"row": i, "participant_id": result["participant_id"]})
            except ValidationError:
                rejected.append({"row": i, "error": "validation"})
            except psycopg.IntegrityError as exc:
                rejected.append({"row": i, "error": exc.sqlstate})
    return {"accepted": accepted, "rejected": rejected}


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
        "full_name",
        q,
        sort,
        descending,
        limit,
        offset,
    )


def create_participant(payload: Participant):
    with connect() as conn:
        return insert(conn, "participants", payload.model_dump())


def get_participant(key: str):
    return read_row("participants", ["participant_id"], key)


def update_participant(key: str, payload: Participant):
    return update_row("participants", ["participant_id"], key, payload)


def delete_participant(key: str):
    return delete_row("participants", ["participant_id"], key)
