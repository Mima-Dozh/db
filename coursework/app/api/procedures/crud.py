"""Shared SQL operations used by explicit API handlers."""

from fastapi import HTTPException
from psycopg import sql

from ...common.database import connect, table_ident


def key_where(keys, key):
    """Разобрать ID (или составной ключ секции) и собрать условие WHERE."""
    try:
        values = [int(part) for part in key.split(":")]
        if len(values) != len(keys) or min(values) < 1:
            raise ValueError()
    except ValueError:
        raise HTTPException(
            422, "Ключ: положительный ID; для секции conference_id:section_no"
        )
    conditions = [sql.SQL("{} = %s").format(sql.Identifier(column)) for column in keys]
    return sql.SQL(" AND ").join(conditions), values


def list_rows(table, model, keys, search_field, q, sort, descending, limit, offset):
    if sort not in list(model.model_fields) + keys:
        raise HTTPException(422, "Неизвестное поле сортировки")
    # Первичный ключ задаёт стабильный порядок при одинаковых значениях sort.
    order_columns = [sort] + [column for column in keys if column != sort]
    direction = sql.SQL("DESC" if descending else "ASC")
    order_by = sql.SQL(", ").join(
        sql.SQL("{} {}").format(sql.Identifier(column), direction)
        for column in order_columns
    )
    search_condition = sql.SQL("{} ILIKE %s").format(sql.Identifier(search_field))
    search_pattern = "%" + q + "%"
    statement = sql.SQL("""
        SELECT * FROM {table}
        WHERE {search_condition}
        ORDER BY {order_by}
        LIMIT %s OFFSET %s
    """).format(
        table=table_ident(table), search_condition=search_condition, order_by=order_by
    )
    count_statement = sql.SQL("SELECT count(*) AS n FROM {} WHERE {}").format(
        table_ident(table), search_condition
    )
    with connect() as conn:
        items = conn.execute(statement, (search_pattern, limit, offset)).fetchall()
        total = conn.execute(count_statement, (search_pattern,)).fetchone()["n"]
    return {"items": items, "total": total, "limit": limit, "offset": offset}


def read_row(table, keys, key):
    where, values = key_where(keys, key)
    with connect() as conn:
        row = conn.execute(
            sql.SQL("SELECT * FROM {} WHERE {}").format(table_ident(table), where),
            values,
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def update_row(table, keys, key, payload):
    where, values = key_where(keys, key)
    data = payload.model_dump()
    for column, value in zip(keys, values):
        if column in data and data[column] != value:
            raise HTTPException(422, "Изменение первичного ключа запрещено")
    assignments = sql.SQL(", ").join(
        sql.SQL("{} = %s").format(sql.Identifier(column)) for column in data
    )
    statement = sql.SQL("UPDATE {} SET {} WHERE {} RETURNING *").format(
        table_ident(table), assignments, where
    )
    with connect() as conn:
        row = conn.execute(statement, list(data.values()) + values).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return row


def delete_row(table, keys, key):
    where, values = key_where(keys, key)
    with connect() as conn:
        row = conn.execute(
            sql.SQL("DELETE FROM {} WHERE {} RETURNING *").format(
                table_ident(table), where
            ),
            values,
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Объект не найден")
    return {"deleted": row}
