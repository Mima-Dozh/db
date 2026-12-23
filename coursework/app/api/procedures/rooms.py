"""Operations for rooms, called by API views."""

from ...common.database import connect, insert
from ..schemas import Room
from .crud import delete_row, list_rows, read_row, update_row


def list_rooms(
    q: str = "",
    sort: str = "room_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    return list_rows(
        "rooms", Room, ["room_id"], "room_name", q, sort, descending, limit, offset
    )


def create_room(payload: Room):
    with connect() as conn:
        return insert(conn, "rooms", payload.model_dump())


def get_room(key: str):
    return read_row("rooms", ["room_id"], key)


def update_room(key: str, payload: Room):
    return update_row("rooms", ["room_id"], key, payload)


def delete_room(key: str):
    return delete_row("rooms", ["room_id"], key)
