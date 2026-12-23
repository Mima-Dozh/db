"""Operations for talks, called by API views."""

from ..schemas import Talk
from .crud import create_row, delete_row, list_rows, read_row, update_row


def list_talks(
    q: str = "",
    sort: str = "talk_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    return list_rows("talks", Talk, ["talk_id"], q, sort, descending, limit, offset)


def create_talk(payload: Talk):
    return create_row("talks", payload)


def get_talk(key: str):
    return read_row("talks", ["talk_id"], key)


def update_talk(key: str, payload: Talk):
    return update_row("talks", ["talk_id"], key, payload)


def delete_talk(key: str):
    return delete_row("talks", ["talk_id"], key)
