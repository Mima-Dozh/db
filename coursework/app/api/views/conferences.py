"""HTTP routes for conferences."""

from fastapi import APIRouter, Query

from ..procedures import conferences as procedures
from ..schemas import Conference
from ..schemas.patch import ConferencePatch

router = APIRouter()


@router.get("/conferences", tags=["conferences"], name="GET_conferences")
def list_conferences(
    q: str = "",
    sort: str = "conference_id",
    descending: bool = False,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return procedures.list_conferences(q, sort, descending, limit, offset)


@router.post(
    "/conferences", tags=["conferences"], name="POST_conferences", status_code=201
)
def create_conference(payload: Conference):
    return procedures.create_conference(payload)


@router.get("/conferences/{key}", tags=["conferences"], name="GET_conferences")
def get_conference(key: str):
    return procedures.get_conference(key)


@router.put("/conferences/{key}", tags=["conferences"], name="PUT_conferences")
def update_conference(key: str, payload: Conference):
    return procedures.update_conference(key, payload)


@router.delete("/conferences/{key}", tags=["conferences"], name="DELETE_conferences")
def delete_conference(key: str):
    return procedures.delete_conference(key)


@router.patch("/conferences/{key}", tags=["conferences"], name="PATCH_conferences")
def patch_conference(key: str, payload: ConferencePatch):
    return procedures.patch_conference(key, payload)
