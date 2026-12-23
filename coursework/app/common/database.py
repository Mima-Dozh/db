"""Database connection and shared SQL helpers."""

import os

import psycopg
from psycopg import sql
from psycopg.rows import dict_row

from .auth_context import current_user_id
from .queries import load_sql


def connect(user_id=None):
    conn = psycopg.connect(
        os.environ.get("DATABASE_URL", ""),
        user=os.environ.get("APP_DB_USER", "conference_app"),
        password=os.environ["APP_DB_PASSWORD"],
        row_factory=dict_row,
    )
    identity = current_user_id.get() if user_id is None else user_id
    try:
        # A session setting remains valid across explicit commit/rollback in callers.
        conn.execute(
            load_sql("queries/system/set_user"),
            (str(identity) if identity is not None else "",),
        )
        conn.commit()
        return conn
    except Exception:
        conn.close()
        raise


def table_ident(name):
    return sql.Identifier("lab1", name)


def insert(conn, table, values):
    columns = list(values)
    column_names = sql.SQL(", ").join(sql.Identifier(column) for column in columns)
    placeholders = sql.SQL(", ").join(sql.Placeholder() for _ in columns)
    statement = sql.SQL(load_sql("queries/crud/insert")).format(
        table_ident(table), column_names, placeholders
    )
    parameters = [values[column] for column in columns]
    return conn.execute(statement, parameters).fetchone()
