"""Database connection with the current user context."""

import os

import psycopg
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
            load_sql("api/auth/set_user"),
            (str(identity) if identity is not None else "",),
        )
        conn.commit()
        return conn
    except Exception:
        conn.close()
        raise
