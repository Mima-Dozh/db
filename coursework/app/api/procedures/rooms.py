"""Operations for rooms, called by API views."""

from ..schemas import Room
from .crud import create_row, delete_row, list_rows, read_row, update_row


def list_rooms(
    q: str = "",
    sort: str = "room_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    return list_rows("rooms", Room, ["room_id"], q, sort, descending, limit, offset)


def create_room(payload: Room):
    return create_row("rooms", payload)


def get_room(key: str):
    return read_row("rooms", ["room_id"], key)


def update_room(key: str, payload: Room):
    return update_row("rooms", ["room_id"], key, payload)


def delete_room(key: str):
    return delete_row("rooms", ["room_id"], key)
