"""Operations for sections, called by API views."""

from ...common.database import connect, insert
from ..schemas import Section
from .crud import delete_row, list_rows, read_row, update_row


def list_sections(
    q: str = "",
    sort: str = "conference_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    return list_rows(
        "sections",
        Section,
        ["conference_id", "section_no"],
        "title",
        q,
        sort,
        descending,
        limit,
        offset,
    )


def create_section(payload: Section):
    with connect() as conn:
        return insert(conn, "sections", payload.model_dump())


def get_section(key: str):
    return read_row("sections", ["conference_id", "section_no"], key)


def update_section(key: str, payload: Section):
    return update_row("sections", ["conference_id", "section_no"], key, payload)


def delete_section(key: str):
    return delete_row("sections", ["conference_id", "section_no"], key)
