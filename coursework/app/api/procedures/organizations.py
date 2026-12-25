"""Operations for organizations, called by API views."""

from fastapi import HTTPException
from psycopg import sql

from ...common.database import connect
from ...common.queries import load_sql
from ..schemas import Organization


def _parse_key(key: str):
    try:
        values = [int(part) for part in key.split(":")]
        if len(values) != 1 or min(values) < 1:
            raise ValueError()
    except ValueError:
        raise HTTPException(
            422, "Ключ: положительный ID; для секции conference_id:section_no"
        )
    return {
        f"key_{column}": value for column, value in zip(["organization_id"], values)
    }


def list_organizations(
    q: str = "",
    sort: str = "organization_id",
    descending: bool = False,
    limit: int = 20,
    offset: int = 0,
):
    if sort not in list(Organization.model_fields) + ["organization_id"]:
        raise HTTPException(422, "Неизвестное поле сортировки")
    order_columns = [sort] + [
        column for column in ["organization_id"] if column != sort
    ]
    direction = sql.SQL("DESC" if descending else "ASC")
    order_by = sql.SQL(", ").join(
        sql.SQL("{} {}").format(sql.Identifier(column), direction)
        for column in order_columns
    )
    statement = sql.SQL(load_sql("api/organizations/list")).format(order_by=order_by)
    with connect() as conn:
        row = conn.execute(
            statement, {"q": q, "limit": limit, "offset": offset}
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def create_organization(payload: Organization):
    with connect() as conn:
        row = conn.execute(
            load_sql("api/organizations/insert"), payload.model_dump()
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def get_organization(key: str):
    parameters = _parse_key(key)
    with connect() as conn:
        row = conn.execute(load_sql("api/organizations/read"), parameters).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def update_organization(key: str, payload: Organization):
    key_parameters = _parse_key(key)
    data = payload.model_dump()
    for column in ["organization_id"]:
        if column in data and data[column] != key_parameters[f"key_{column}"]:
            raise HTTPException(422, "Изменение первичного ключа запрещено")
    with connect() as conn:
        row = conn.execute(
            load_sql("api/organizations/update"), data | key_parameters
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def delete_organization(key: str):
    parameters = _parse_key(key)
    with connect() as conn:
        row = conn.execute(load_sql("api/organizations/delete"), parameters).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return {"deleted": row}
