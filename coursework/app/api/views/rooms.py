"""HTTP routes for rooms."""

from fastapi import APIRouter, Query

from ..procedures import rooms as procedures
from ..schemas import Room
from ..schemas.patch import RoomPatch

router = APIRouter()


@router.get("/rooms", tags=["rooms"], name="GET_rooms")
def list_rooms(
    q: str = "",
    sort: str = "room_id",
    descending: bool = False,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return procedures.list_rooms(q, sort, descending, limit, offset)


@router.post("/rooms", tags=["rooms"], name="POST_rooms", status_code=201)
def create_room(payload: Room):
    return procedures.create_room(payload)


@router.get("/rooms/{key}", tags=["rooms"], name="GET_rooms")
def get_room(key: str):
    return procedures.get_room(key)


@router.put("/rooms/{key}", tags=["rooms"], name="PUT_rooms")
def update_room(key: str, payload: Room):
    return procedures.update_room(key, payload)


@router.delete("/rooms/{key}", tags=["rooms"], name="DELETE_rooms")
def delete_room(key: str):
    return procedures.delete_room(key)


@router.patch("/rooms/{key}", tags=["rooms"], name="PATCH_rooms")
def patch_room(key: str, payload: RoomPatch):
    return procedures.patch_room(key, payload)
