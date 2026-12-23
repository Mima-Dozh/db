"""Operations for talks, called by API views."""

from ...common.database import connect, insert
from ..schemas import Talk
from .crud import delete_row, list_rows, read_row, update_row


def list_talks(
    q: str = "",
    sort: str = "talk_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    return list_rows(
        "talks", Talk, ["talk_id"], "title", q, sort, descending, limit, offset
    )


def create_talk(payload: Talk):
    with connect() as conn:
        return insert(conn, "talks", payload.model_dump())


def get_talk(key: str):
    return read_row("talks", ["talk_id"], key)


def update_talk(key: str, payload: Talk):
    return update_row("talks", ["talk_id"], key, payload)


def delete_talk(key: str):
    return delete_row("talks", ["talk_id"], key)
