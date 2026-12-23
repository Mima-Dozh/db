"""Запись пользователя на чужое мероприятие без доступа к его управлению."""

import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def attendee(admin):
    admin.execute("DELETE FROM auth_rate_limits")
    with TestClient(app) as visitor:
        response = visitor.post(
            "/auth/register",
            headers={"X-Requested-With": "conference-app"},
            json={
                "name": "Участник",
                "email": f"{uuid.uuid4().hex}@example.org",
                "password": "test-pass-123",
            },
        )
        assert response.status_code == 201, response.text
        visitor.headers["X-CSRF-Token"] = response.json()["csrf_token"]
        yield visitor


def test_signup_and_organizer_confirmation(attendee, client, scenario):
    cid, _ = scenario
    events = attendee.get("/catalog/events", params={"limit": 100}).json()["items"]
    event = next(event for event in events if event["conference_id"] == cid)
    assert event["registration_status"] is None
    assert not {"owner_id", "email", "user_id"} & event.keys()
    assert attendee.get(f"/conferences/{cid}").status_code == 404
    assert (
        attendee.put(f"/conferences/{cid}/capacity", json={"capacity": 10}).status_code
        == 404
    )
    path = f"/catalog/events/{cid}/signup"
    response = attendee.post(path)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "registered"
    assert attendee.post(path).json() == response.json()
    rows = client.get("/registrations", params={"conference_id": cid}).json()
    email = attendee.get("/auth/me").json()["user"]["email"]
    record = next(row for row in rows if row["email"] == email)
    pid = record["participant_id"]
    assert client.delete(f"/participants/{pid}").status_code == 404
    assert (
        client.post(
            f"/registrations/{cid}/{pid}/confirm", json={"amount": 100}
        ).status_code
        == 200
    )
    assert attendee.post(path).json()["status"] == "confirmed"
    page = attendee.get("/catalog/events", params={"limit": 100}).json()
    assert (
        next(row for row in page["items"] if row["conference_id"] == cid)[
            "registration_status"
        ]
        == "confirmed"
    )
    organizer_page = client.get("/catalog/events", params={"limit": 100}).json()
    assert (
        next(row for row in organizer_page["items"] if row["conference_id"] == cid)[
            "registration_status"
        ]
        is None
    )
    assert (
        client.post(
            f"/registrations/{cid}/{pid}/cancel", json={"reason": "Отмена"}
        ).status_code
        == 200
    )
    assert attendee.post(path).json()["status"] == "cancelled"


def test_catalog_guests_csrf_and_missing_event(attendee, anonymous_client):
    assert anonymous_client.get("/catalog/events").status_code == 401
    assert anonymous_client.post("/catalog/events/1/signup").status_code == 401
    assert (
        attendee.post(
            "/catalog/events/1/signup", headers={"X-CSRF-Token": ""}
        ).status_code
        == 403
    )
    assert attendee.post("/catalog/events/999999999/signup").status_code == 404
    assert attendee.post("/catalog/events/-1/signup").status_code == 422
    assert attendee.get("/catalog/events", params={"limit": 0}).status_code == 422


def test_full_and_past_events_reject_signup(attendee, client, admin, scenario):
    cid, pids = scenario
    assert (
        client.post(
            f"/registrations/{cid}/{pids[0]}/confirm", json={"amount": 100}
        ).status_code
        == 200
    )
    response = attendee.post(f"/catalog/events/{cid}/signup")
    assert response.status_code == 409
    assert response.json()["detail"] == "Свободных мест больше нет"
    admin.execute(
        "UPDATE conferences SET starts_on='2020-01-01', ends_on='2020-01-01' WHERE conference_id=%s",
        (cid,),
    )
    response = attendee.post(f"/catalog/events/{cid}/signup")
    assert response.status_code == 409
    assert response.json()["detail"] == "Запись на это мероприятие закрыта"
    assert cid not in [
        row["conference_id"] for row in attendee.get("/catalog/events").json()["items"]
    ]
    assert (
        admin.execute(
            "SELECT count(*) FROM registrations WHERE conference_id=%s AND user_id IS NOT NULL",
            (cid,),
        ).fetchone()[0]
        == 0
    )


def test_catalog_pagination(attendee):
    page = attendee.get("/catalog/events", params={"limit": 1}).json()
    assert len(page["items"]) <= 1
    empty = attendee.get(
        "/catalog/events", params={"offset": page["total"] + 100}
    ).json()
    assert empty == {"items": [], "total": page["total"]}
