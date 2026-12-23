"""Operations for system, called by API views."""

from ...common.database import connect
from ...common.queries import load_sql


def health():
    with connect() as conn:
        conn.execute(load_sql("queries/system/health"))
    return {"status": "ok"}
