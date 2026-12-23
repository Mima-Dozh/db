"""SQL-файлы доступны независимо от рабочей директории процесса."""

import pytest
from psycopg import sql

from app.common.queries import load_sql


def test_query_loading_does_not_depend_on_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    load_sql.cache_clear()
    query = load_sql("api/auth/find_user")
    assert "lab1.users" in query
    assert "%s" in query


@pytest.mark.parametrize("name", ["../outside", "/tmp/outside"])
def test_query_cannot_leave_sql_directory(name):
    with pytest.raises(ValueError):
        load_sql(name)


def test_unknown_query_is_reported():
    with pytest.raises(FileNotFoundError):
        load_sql("api/missing_query")


def test_sql_template_keeps_identifiers_separate_from_values():
    statement = sql.SQL(load_sql("api/conferences/list")).format(
        order_by=sql.Identifier('example"column'),
    )
    rendered = statement.as_string()
    assert 'ORDER BY "example""column"' in rendered
    assert "title ILIKE ('%%' || %(q)s || '%%')" in rendered
