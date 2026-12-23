"""HTTP routes for organizations."""

from fastapi import APIRouter, Query

from ..procedures import organizations as procedures
from ..schemas import Organization

router = APIRouter()


@router.get("/organizations", tags=["organizations"], name="GET_organizations")
def list_organizations(
    q: str = "",
    sort: str = "organization_id",
    descending: bool = False,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return procedures.list_organizations(q, sort, descending, limit, offset)


@router.post(
    "/organizations", tags=["organizations"], name="POST_organizations", status_code=201
)
def create_organization(payload: Organization):
    return procedures.create_organization(payload)


@router.get("/organizations/{key}", tags=["organizations"], name="GET_organizations")
def get_organization(key: str):
    return procedures.get_organization(key)


@router.put("/organizations/{key}", tags=["organizations"], name="PUT_organizations")
def update_organization(key: str, payload: Organization):
    return procedures.update_organization(key, payload)


@router.delete(
    "/organizations/{key}", tags=["organizations"], name="DELETE_organizations"
)
def delete_organization(key: str):
    return procedures.delete_organization(key)
