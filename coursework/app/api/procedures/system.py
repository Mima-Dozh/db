"""Operations for system, called by API views."""

from ...common.database import connect


def health():
    with connect() as conn:
        conn.execute("SELECT 1 FROM lab1.conferences LIMIT 1")
    return {"status": "ok"}
