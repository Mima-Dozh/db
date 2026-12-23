"""Operations for organizations, called by API views."""

from ...common.database import connect, insert
from ..schemas import Organization
from .crud import delete_row, list_rows, read_row, update_row


def list_organizations(
    q: str = "",
    sort: str = "organization_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    return list_rows(
        "organizations",
        Organization,
        ["organization_id"],
        "name",
        q,
        sort,
        descending,
        limit,
        offset,
    )


def create_organization(payload: Organization):
    with connect() as conn:
        return insert(conn, "organizations", payload.model_dump())


def get_organization(key: str):
    return read_row("organizations", ["organization_id"], key)


def update_organization(key: str, payload: Organization):
    return update_row("organizations", ["organization_id"], key, payload)


def delete_organization(key: str):
    return delete_row("organizations", ["organization_id"], key)
