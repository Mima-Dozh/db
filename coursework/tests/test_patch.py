"""Partial updates preserve omitted values and all existing business checks."""

import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api.procedures.rooms import patch_room
from app.api.schemas.patch import RoomPatch
from app.common.auth_context import current_user_id


@pytest.fixture
def patch_objects(client):
    def create(entity, payload):
        response = client.post(f"/{entity}", json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    conference = create("conferences", {
        "title": "PATCH conference", "starts_on": "2029-01-01",
        "ends_on": "2029-01-01", "start_time": "09:00", "end_time": "18:00",
        "description": "Original description", "capacity": 20,
    })
    room = create("rooms", {
        "venue_address": uuid.uuid4().hex, "room_name": "Original room", "capacity": 30,
    })
    participant = create("participants", {
        "full_name": "Speaker", "email": uuid.uuid4().hex + "@example.org",
    })
    section = create("sections", {
        "conference_id": conference["conference_id"], "section_no": 1,
        "title": "Original section", "room_id": room["room_id"],
        "starts_at": "2029-01-01T10:00:00+03:00",
        "ends_at": "2029-01-01T11:00:00+03:00",
    })
    talk = create("talks", {
        "conference_id": conference["conference_id"], "section_no": 1,
        "speaker_id": participant["participant_id"], "title": "Original talk",
        "duration_minutes": 40,
    })
    objects = {
        "conferences": (str(conference["conference_id"]), conference, "title"),
        "rooms": (str(room["room_id"]), room, "room_name"),
        "sections": (f"{conference['conference_id']}:1", section, "title"),
        "talks": (str(talk["talk_id"]), talk, "title"),
    }
    yield objects
    for entity in ("talks", "sections", "rooms", "conferences"):
        client.delete(f"/{entity}/{objects[entity][0]}")
    client.delete(f"/participants/{participant['participant_id']}")


@pytest.mark.parametrize("entity", ["conferences", "rooms", "sections", "talks"])
def test_patch_preserves_fields_and_rejects_invalid_input(client, patch_objects, entity):
    key, original, field = patch_objects[entity]
    path = f"/{entity}/{key}"
    response = client.patch(path, json={field: "Changed"})
    assert response.status_code == 200, response.text
    expected = {**original, field: "Changed"}
    assert response.json() == expected
    assert client.get(path).json() == expected
    for payload in ({}, {field: None}, {"owner_id": 1}, {"unknown": 1}, {field: " "}):
        assert client.patch(path, json=payload).status_code == 422
        assert client.get(path).json() == expected
    assert client.patch(path, json={field: "Oops"}, headers={"X-CSRF-Token": ""}).status_code == 403
    with TestClient(app) as anonymous:
        assert anonymous.patch(path, json={field: "Oops"}).status_code == 401
        signup = anonymous.post("/auth/register", headers={"X-Requested-With": "conference-app"}, json={
            "name": "Other", "email": uuid.uuid4().hex + "@example.org", "password": "GoodPass123!",
        })
        assert signup.status_code == 201
        anonymous.headers["X-CSRF-Token"] = signup.json()["csrf_token"]
        assert anonymous.patch(path, json={field: "Oops"}).status_code == 404
    missing = "9223372036854775807:1" if entity == "sections" else "9223372036854775807"
    assert client.patch(f"/{entity}/{missing}", json={field: "New"}).status_code == 404


def test_conference_patch_null_and_merged_validation(client, patch_objects):
    key, original, _ = patch_objects["conferences"]
    path = f"/conferences/{key}"
    response = client.patch(path, json={"description": None, "capacity": 25})
    assert response.status_code == 200, response.text
    assert response.json()["description"] is None
    assert response.json()["capacity"] == 25
    for payload in ({"start_time": "19:00"}, {"end_time": None}, {"capacity": None},
                    {"start_time": "10:00+03:00"}, {"conference_id": int(key)}):
        assert client.patch(path, json=payload).status_code == 422
    response = client.patch(path, json={"start_time": "10:00"})
    assert response.status_code == 200
    assert response.json()["end_time"] == original["end_time"]
    assert response.json()["capacity"] == 25
    assert client.patch(path, json={"start_time": None, "end_time": None}).status_code == 200


def test_patch_program_constraints_are_atomic(client, patch_objects):
    section = f"/sections/{patch_objects['sections'][0]}"
    talk = f"/talks/{patch_objects['talks'][0]}"
    assert client.patch(section, json={"starts_at": "2029-01-01T10:00:00"}).status_code == 422
    assert client.patch(section, json={"ends_at": "2029-01-01T10:30:00+03:00"}).status_code == 409
    assert client.patch(talk, json={"title": "Must roll back", "duration_minutes": 70}).status_code == 409
    assert client.get(talk).json() == patch_objects["talks"][1]
    for path in (section, talk):
        assert client.patch(path, json={"section_no": 2}).status_code == 422
        assert client.patch(path, json={"conference_id": 1}).status_code == 422
    assert client.patch(talk, json={"duration_minutes": 30}).status_code == 200
    assert client.patch(section, json={"ends_at": "2029-01-01T10:30:00+03:00"}).status_code == 200


def test_concurrent_patch_preserves_both_changes(client, admin, patch_objects):
    key = patch_objects["rooms"][0]
    user_id = current_user_id.get()
    barrier = Barrier(2)

    def update(changes):
        marker = current_user_id.set(user_id)
        try:
            barrier.wait(timeout=5)
            return patch_room(key, RoomPatch.model_validate(changes))
        finally:
            current_user_id.reset(marker)

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(update, changes) for changes in (
            {"room_name": "Concurrent name"}, {"capacity": 55},
        )]
        for future in futures:
            assert future.result(timeout=5)["room_id"] == int(key)
    row = client.get(f"/rooms/{key}").json()
    assert row["room_name"] == "Concurrent name"
    assert row["capacity"] == 55
