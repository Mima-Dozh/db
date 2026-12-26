"""HTTP routes for sections."""

from fastapi import APIRouter, Query

from ..procedures import sections as procedures
from ..schemas import Section
from ..schemas.patch import SectionPatch

router = APIRouter()


@router.get("/sections", tags=["sections"], name="GET_sections")
def list_sections(
    q: str = "",
    sort: str = "conference_id",
    descending: bool = False,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return procedures.list_sections(q, sort, descending, limit, offset)


@router.post("/sections", tags=["sections"], name="POST_sections", status_code=201)
def create_section(payload: Section):
    return procedures.create_section(payload)


@router.get("/sections/{key}", tags=["sections"], name="GET_sections")
def get_section(key: str):
    return procedures.get_section(key)


@router.put("/sections/{key}", tags=["sections"], name="PUT_sections")
def update_section(key: str, payload: Section):
    return procedures.update_section(key, payload)


@router.delete("/sections/{key}", tags=["sections"], name="DELETE_sections")
def delete_section(key: str):
    return procedures.delete_section(key)


@router.patch("/sections/{key}", tags=["sections"], name="PATCH_sections")
def patch_section(key: str, payload: SectionPatch):
    return procedures.patch_section(key, payload)
