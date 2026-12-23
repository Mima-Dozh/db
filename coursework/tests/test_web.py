"""The web page and its assets ship with the application."""

import uuid

import pytest


def test_web_page_and_assets(anonymous_client):
    client = anonymous_client
    redirect = client.get("/", follow_redirects=False)
    assert redirect.status_code == 303
    assert redirect.headers["location"] == "/events"
    page = client.get("/events")
    assert page.status_code == 200
    assert "text/html" in page.headers["content-type"]
    assert "Создать мероприятие" in page.text
    assert "Организация-организатор" in page.text
    assert 'href="/organizers"' in page.text
    assert 'id="record-form"' not in page.text
    assert 'id="auth-form"' not in page.text
    for path in (
        "/static/styles.css",
        "/static/events.js",
        "/static/auth.js",
        "/static/common.js",
        "/static/manage.js",
    ):
        assert client.get(path).status_code == 200
    assert "/" not in client.get("/openapi.json").json()["paths"]


@pytest.mark.parametrize(
    "path, form_id, script",
    [
        ("/login", "auth-form", "auth.js"),
        ("/register", "auth-form", "auth.js"),
        ("/events", "event-form", "events.js"),
        ("/organizers", "record-form", "manage.js"),
        ("/manage/organizations", "record-form", "manage.js"),
    ],
)
def test_separate_pages(anonymous_client, path, form_id, script):
    response = anonymous_client.get(path)
    assert response.status_code == 200
    assert "{%" not in response.text
    assert "{{" not in response.text
    assert f'id="{form_id}"' in response.text
    assert f'src="/static/{script}"' in response.text
    assert 'src="/static/common.js"' in response.text
    assert response.headers["cache-control"] == "no-store"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert path not in anonymous_client.get("/openapi.json").json()["paths"]
    if path in ("/organizers", "/manage/organizations"):
        assert 'data-entity="organizations"' in response.text
        assert 'href="/organizers" aria-current="page"' in response.text
    if path == "/register":
        assert 'id="account-confirm"' in response.text
    if path == "/login":
        assert 'id="account-confirm"' not in response.text
    if path in ("/events", "/organizers"):
        assert 'id="workspace" hidden' in response.text


def test_templates_are_not_exposed_as_static_files(anonymous_client):
    assert anonymous_client.get("/static/base.html").status_code == 404


def test_create_event_and_find_in_latest_list(client):
    title = "Мероприятие из формы " + uuid.uuid4().hex
    payload = {
        "title": title,
        "starts_on": "2029-03-10",
        "ends_on": "2029-03-11",
        "registration_fee": "1234.56",
    }
    created = client.post("/conferences", json=payload)
    assert created.status_code == 201, created.text
    ident = created.json()["conference_id"]
    try:
        latest = client.get(
            "/conferences",
            params={
                "sort": "conference_id",
                "descending": True,
                "limit": 5,
                "offset": 0,
            },
        )
        assert latest.status_code == 200
        event = next(
            row for row in latest.json()["items"] if row["conference_id"] == ident
        )
        assert event["title"] == title
        assert event["starts_on"] == payload["starts_on"]
        assert float(event["registration_fee"]) == 1234.56
    finally:
        assert client.delete(f"/conferences/{ident}").status_code == 200
