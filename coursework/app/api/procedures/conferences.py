"""Operations for conferences, called by API views."""

from ...common.database import connect, insert
from ..schemas import Conference
from .crud import delete_row, list_rows, read_row, update_row


def list_conferences(
    q: str = "",
    sort: str = "conference_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    return list_rows(
        "conferences",
        Conference,
        ["conference_id"],
        "title",
        q,
        sort,
        descending,
        limit,
        offset,
    )


def create_conference(payload: Conference):
    with connect() as conn:
        return insert(conn, "conferences", payload.model_dump())


def get_conference(key: str):
    return read_row("conferences", ["conference_id"], key)


def update_conference(key: str, payload: Conference):
    return update_row("conferences", ["conference_id"], key, payload)


def delete_conference(key: str):
    return delete_row("conferences", ["conference_id"], key)
