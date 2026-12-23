"""Загрузка SQL из файлов; значения передаются отдельно в conn.execute()."""

from functools import lru_cache
from pathlib import Path

SQL_ROOT = Path(__file__).resolve().parents[2] / "sql"


@lru_cache(maxsize=256)
def load_sql(name: str) -> str:
    """Прочитать файл относительно sql/, например queries/auth/find_user."""
    path = (SQL_ROOT / f"{name}.sql").resolve()
    if not path.is_relative_to(SQL_ROOT):
        raise ValueError("SQL-файл должен находиться в директории sql")
    return path.read_text(encoding="utf-8").strip().removesuffix(";")
