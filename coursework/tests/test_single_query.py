"""Одна основная операция ручки — один execute, отдельно от авторизации."""

import importlib
import uuid

import pytest
from psycopg.types.json import Jsonb

from app.common.database import connect
from app.common.queries import load_sql


@pytest.fixture
def main_queries(monkeypatch, client):
    queries = []

    class CountedConnection:
        def __init__(self):
            # Настройка RLS соединения не является запросом основной операции.
            self.connection = connect()

        def __enter__(self):
            self.connection.__enter__()
            return self

        def __exit__(self, *args):
            return self.connection.__exit__(*args)

        def execute(self, query, parameters=None):
            queries.append(query)
            return self.connection.execute(query, parameters)

    for module_name in (
        "conferences",
        "organizations",
        "rooms",
        "sections",
        "talks",
        "catalog",
        "business",
        "participants",
        "reports",
    ):
        module = importlib.import_module(f"app.api.procedures.{module_name}")
        monkeypatch.setattr(module, "connect", CountedConnection)
    return queries


@pytest.mark.parametrize(
    "entity,keys",
    [
        ("conferences", ["conference_id"]),
        ("organizations", ["organization_id"]),
        ("participants", ["participant_id"]),
        ("rooms", ["room_id"]),
        ("sections", ["conference_id", "section_no"]),
        ("talks", ["talk_id"]),
    ],
)
def test_list_and_total_use_one_query(client, main_queries, entity, keys):
    response = client.get(f"/{entity}", params={"limit": 2, "descending": True})
    assert response.status_code == 200, response.text
    assert len(main_queries) == 1
    page = response.json()
    assert page["limit"] == 2 and page["offset"] == 0
    assert len(page["items"]) == min(page["total"], 2)
    for item in page["items"]:
        key = ":".join(str(item[column]) for column in keys)
        main_queries.clear()
        assert client.get(f"/{entity}/{key}").json() == item
        assert len(main_queries) == 1

    main_queries.clear()
    offset = page["total"] + 100
    empty_page = client.get(f"/{entity}", params={"limit": 2, "offset": offset})
    assert empty_page.json() == {
        "items": [],
        "total": page["total"],
        "limit": 2,
        "offset": offset,
    }
    assert len(main_queries) == 1

    main_queries.clear()
    no_matches = client.get(f"/{entity}", params={"q": uuid.uuid4().hex})
    assert no_matches.json() == {"items": [], "total": 0, "limit": 20, "offset": 0}
    assert len(main_queries) == 1


def test_catalog_uses_one_query(client, main_queries, scenario):
    assert client.get("/catalog/events").status_code == 200
    assert len(main_queries) == 1
    main_queries.clear()
    assert client.post(f"/catalog/events/{scenario[0]}/signup").status_code == 200
    assert len(main_queries) == 1


def test_list_keeps_order_when_sort_values_match(client, main_queries):
    name = "Порядок " + uuid.uuid4().hex
    ids = []
    for _ in range(3):
        main_queries.clear()
        created = client.post("/organizations", json={"name": name})
        assert created.status_code == 201
        assert len(main_queries) == 1
        ids.append(created.json()["organization_id"])
    for descending in (False, True):
        main_queries.clear()
        page = client.get(
            "/organizations",
            params={
                "q": name,
                "sort": "name",
                "descending": descending,
                "limit": 2,
            },
        ).json()
        assert len(main_queries) == 1
        assert page["total"] == 3
        assert [row["organization_id"] for row in page["items"]] == sorted(
            ids, reverse=descending
        )[:2]
    for ident in ids:
        main_queries.clear()
        assert client.delete(f"/organizations/{ident}").status_code == 200
        assert len(main_queries) == 1


def test_import_uses_one_query_and_preserves_row_errors(client, main_queries):
    email = uuid.uuid4().hex + "@example.org"
    row = {"full_name": "Импорт", "email": email}
    response = client.post(
        "/participants/import",
        json={
            "rows": [
                row,
                row,
                {"full_name": "", "email": "bad"},
                {**row, "email": "second." + email},
                row,
            ]
        },
    )
    assert response.status_code == 200, response.text
    assert len(main_queries) == 1
    result = response.json()
    assert [row["row"] for row in result["accepted"]] == [1, 4]
    assert result["rejected"] == [
        {"row": 2, "error": "23505"},
        {"row": 3, "error": "validation"},
        {"row": 5, "error": "23505"},
    ]

    main_queries.clear()
    response = client.post("/participants/import", json={"rows": [{}, {}]})
    assert response.status_code == 200
    assert response.json() == {
        "accepted": [],
        "rejected": [
            {"row": 1, "error": "validation"},
            {"row": 2, "error": "validation"},
        ],
    }
    assert len(main_queries) == 1


def test_import_respects_outer_rollback(admin):
    email = uuid.uuid4().hex + "@example.org"
    with connect() as connection:
        result = connection.execute(
            load_sql("api/participants/import"),
            (
                Jsonb(
                    [
                        {
                            "row": 1,
                            "participant": {"full_name": "Откат", "email": email},
                        },
                    ]
                ),
            ),
        ).fetchone()["result"]
        assert len(result["accepted"]) == 1
        connection.rollback()
    assert (
        admin.execute(
            "SELECT count(*) FROM lab1.participants WHERE email=%s", (email,)
        ).fetchone()[0]
        == 0
    )


@pytest.mark.parametrize("path", ["/sales", "/registrations", "/reports/03_finance"])
def test_other_read_operations_use_one_query(client, main_queries, path):
    response = client.get(path)
    assert response.status_code == 200, response.text
    assert len(main_queries) == 1


def test_conference_settings_use_one_query(client, main_queries):
    payload = {
        "title": "Один запрос",
        "starts_on": "2029-01-01",
        "ends_on": "2029-01-01",
        "start_time": "09:00",
        "end_time": "18:00",
        "capacity": 20,
        "description": "Описание",
        "venue_address": "Адрес",
        "registration_fee": 0,
    }
    response = client.post("/conferences", json=payload)
    assert response.status_code == 201, response.text
    assert len(main_queries) == 1
    path = f"/conferences/{response.json()['conference_id']}"
    main_queries.clear()
    response = client.put(path, json={**payload, "capacity": 30})
    assert response.status_code == 200, response.text
    assert response.json()["capacity"] == 30
    assert len(main_queries) == 1
    client.delete(path)
