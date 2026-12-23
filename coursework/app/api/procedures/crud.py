"""Shared SQL operations used by explicit API handlers."""

from fastapi import HTTPException
from psycopg import sql

from ...common.database import connect
from ...common.queries import load_sql


def fetch_row(statement, parameters):
    with connect() as conn:
        row = conn.execute(statement, parameters).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def parse_key(keys, key):
    """Разобрать ID (или составной ключ секции) в параметры SQL-запроса."""
    try:
        values = [int(part) for part in key.split(":")]
        if len(values) != len(keys) or min(values) < 1:
            raise ValueError()
    except ValueError:
        raise HTTPException(
            422, "Ключ: положительный ID; для секции conference_id:section_no"
        )
    return {f"key_{column}": value for column, value in zip(keys, values)}


def list_rows(table, model, keys, q, sort, descending, limit, offset):
    if sort not in list(model.model_fields) + keys:
        raise HTTPException(422, "Неизвестное поле сортировки")
    # Первичный ключ задаёт стабильный порядок при одинаковых значениях sort.
    order_columns = [sort] + [column for column in keys if column != sort]
    direction = sql.SQL("DESC" if descending else "ASC")
    order_by = sql.SQL(", ").join(
        sql.SQL("{} {}").format(sql.Identifier(column), direction)
        for column in order_columns
    )
    statement = sql.SQL(load_sql(f"api/{table}/list")).format(order_by=order_by)
    return fetch_row(statement, {"q": q, "limit": limit, "offset": offset})


def create_row(table, payload):
    return fetch_row(load_sql(f"api/{table}/insert"), payload.model_dump())


def read_row(table, keys, key):
    return fetch_row(load_sql(f"api/{table}/read"), parse_key(keys, key))


def update_row(table, keys, key, payload):
    key_parameters = parse_key(keys, key)
    data = payload.model_dump()
    for column in keys:
        if column in data and data[column] != key_parameters[f"key_{column}"]:
            raise HTTPException(422, "Изменение первичного ключа запрещено")
    return fetch_row(load_sql(f"api/{table}/update"), data | key_parameters)


def delete_row(table, keys, key):
    row = fetch_row(load_sql(f"api/{table}/delete"), parse_key(keys, key))
    return {"deleted": row}
