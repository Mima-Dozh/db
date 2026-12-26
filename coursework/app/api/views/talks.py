"""HTTP routes for talks."""

from fastapi import APIRouter, Query

from ..procedures import talks as procedures
from ..schemas import Talk
from ..schemas.patch import TalkPatch

router = APIRouter()


@router.get("/talks", tags=["talks"], name="GET_talks")
def list_talks(
    q: str = "",
    sort: str = "talk_id",
    descending: bool = False,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return procedures.list_talks(q, sort, descending, limit, offset)


@router.post("/talks", tags=["talks"], name="POST_talks", status_code=201)
def create_talk(payload: Talk):
    return procedures.create_talk(payload)


@router.get("/talks/{key}", tags=["talks"], name="GET_talks")
def get_talk(key: str):
    return procedures.get_talk(key)


@router.put("/talks/{key}", tags=["talks"], name="PUT_talks")
def update_talk(key: str, payload: Talk):
    return procedures.update_talk(key, payload)


@router.delete("/talks/{key}", tags=["talks"], name="DELETE_talks")
def delete_talk(key: str):
    return procedures.delete_talk(key)


@router.patch("/talks/{key}", tags=["talks"], name="PATCH_talks")
def patch_talk(key: str, payload: TalkPatch):
    return procedures.patch_talk(key, payload)
