"""Время, описание, место и вместимость конференции."""

import uuid

import psycopg
import pytest


def event_payload(**changes):
    return {
        "title": "Настройки " + uuid.uuid4().hex,
        "starts_on": "2029-03-10",
        "ends_on": "2029-03-10",
        "start_time": "09:00",
        "end_time": "18:00",
        "description": "Доклады и обсуждения\nДля разработчиков",
        "venue_address": "Москва, конференц-зал",
        "capacity": 50,
        "registration_fee": "100.50",
        **changes,
    }


def test_event_settings_create_read_list_update(client):
    payload = event_payload()
    response = client.post("/conferences", json=payload)
    assert response.status_code == 201, response.text
    created = response.json()
    path = f"/conferences/{created['conference_id']}"
    try:
        assert created["start_time"] == "09:00:00"
        assert created["end_time"] == "18:00:00"
        for field in ("description", "venue_address", "capacity"):
            assert created[field] == payload[field]
        assert client.get(path).json() == created
        assert client.get("/conferences", params={"q": payload["title"]}).json()[
            "items"
        ] == [created]
        changes = {
            **payload,
            "end_time": "19:30",
            "capacity": 80,
            "description": "Обновлено",
            "venue_address": "Другой зал",
        }
        response = client.put(path, json=changes)
        assert response.status_code == 200, response.text
        updated = response.json()
        assert updated["end_time"] == "19:30:00"
        assert updated["capacity"] == 80
        assert updated["description"] == "Обновлено"
        assert updated["venue_address"] == "Другой зал"
        assert client.get(path).json() == updated
    finally:
        assert client.delete(path).status_code == 200


@pytest.mark.parametrize(
    "changes",
    [
        {"end_time": "08:00"},
        {"end_time": "09:00"},
        {"end_time": None},
        {"start_time": "09:00+03:00"},
        {"start_time": "24:00"},
        {"capacity": 0},
        {"capacity": 1.5},
        {"description": "x" * 10001},
        {"venue_address": "x" * 251},
    ],
)
def test_event_settings_validation(client, changes):
    response = client.post("/conferences", json=event_payload(**changes))
    assert response.status_code == 422, response.text


def test_event_can_end_next_day(client):
    response = client.post(
        "/conferences",
        json=event_payload(
            start_time="23:00",
            ends_on="2029-03-11",
            end_time="01:00",
        ),
    )
    assert response.status_code == 201, response.text
    assert (
        client.delete(f"/conferences/{response.json()['conference_id']}").status_code
        == 200
    )


def test_capacity_failure_rolls_back_other_edits(client, scenario):
    cid, (pid, _) = scenario
    assert (
        client.post(
            f"/registrations/{cid}/{pid}/confirm", json={"amount": 100}
        ).status_code
        == 200
    )
    before = client.get(f"/conferences/{cid}").json()
    payload = {
        key: before[key]
        for key in (
            "title",
            "starts_on",
            "ends_on",
            "start_time",
            "end_time",
            "description",
            "venue_address",
            "capacity",
            "registration_fee",
            "organization_id",
        )
    }
    # Вместимость 0 отклоняется API; две подтверждённые регистрации проверяют SQL-ограничение.
    assert (
        client.put(f"/conferences/{cid}/capacity", json={"capacity": 2}).status_code
        == 200
    )
    second_pid = scenario[1][1]
    assert (
        client.post(
            f"/registrations/{cid}/{second_pid}/confirm", json={"amount": 100}
        ).status_code
        == 200
    )
    before = client.get(f"/conferences/{cid}").json()
    response = client.put(
        f"/conferences/{cid}", json={**payload, "title": "Не сохранять", "capacity": 1}
    )
    assert response.status_code == 409, response.text
    assert client.get(f"/conferences/{cid}").json() == before


def test_omitted_capacity_keeps_previous_value(client):
    payload = event_payload(capacity=23)
    created = client.post("/conferences", json=payload).json()
    path = f"/conferences/{created['conference_id']}"
    del payload["capacity"]
    try:
        response = client.put(path, json=payload)
        assert response.status_code == 200
        assert response.json()["capacity"] == 23
    finally:
        client.delete(path)


def test_legacy_conferences_keep_unknown_details(admin):
    assert (
        admin.execute("""
        SELECT count(*) FROM conferences
        WHERE conference_id <= 7
          AND (start_time IS NOT NULL OR end_time IS NOT NULL
               OR description IS NOT NULL OR venue_address IS NOT NULL)
    """).fetchone()[0]
        == 0
    )


@pytest.mark.parametrize("start,end", [("10:00", "09:00"), ("10:00", None)])
def test_database_checks_time_range(admin, start, end):
    with pytest.raises(psycopg.errors.CheckViolation):
        admin.execute(
            """
            INSERT INTO conferences(title, starts_on, ends_on, start_time, end_time)
            VALUES ('Некорректное время', '2029-01-01', '2029-01-01', %s, %s)
        """,
            (start, end),
        )


def test_event_form_contains_settings(anonymous_client):
    page = anonymous_client.get("/events").text
    for field in (
        "start_time",
        "end_time",
        "description",
        "venue_address",
        "capacity",
        "cancel-edit",
    ):
        assert f'id="{field}"' in page
