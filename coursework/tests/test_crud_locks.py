"""CRUD locks the target before mutation and keeps the lock until transaction end."""

import pytest
from psycopg import errors

from app.common.database import connect
from app.common.queries import load_sql


@pytest.mark.parametrize("operation", ["update", "delete"])
def test_room_mutation_waits_for_lock_and_can_retry(client, admin, operation):
    payload = {"venue_address": "Lock test", "room_name": "A", "capacity": 10}
    created = client.post("/rooms", json=payload)
    assert created.status_code == 201
    room_id = created.json()["room_id"]
    other = client.post("/rooms", json={**payload, "room_name": "B"}).json()
    params = {**payload, "room_name": "Updated", "key_room_id": room_id}
    try:
        with connect() as blocker, connect() as worker:
            # KEY SHARE permits an ordinary non-key UPDATE, but blocks FOR UPDATE.
            blocker.execute(
                "SELECT room_id FROM lab1.rooms WHERE room_id=%s FOR KEY SHARE",
                (room_id,),
            )
            worker.execute("SET LOCAL lock_timeout='100ms'")
            with pytest.raises(errors.LockNotAvailable):
                worker.execute(load_sql(f"api/rooms/{operation}"), params)
            worker.rollback()
            assert admin.execute(
                "SELECT room_name FROM lab1.rooms WHERE room_id=%s", (room_id,)
            ).fetchone()[0] == "A"

            # A different row remains available while the target is locked.
            worker.execute("SET LOCAL lock_timeout='100ms'")
            worker.execute(
                load_sql("api/rooms/update"),
                {**payload, "room_name": "B updated", "key_room_id": other["room_id"]},
            )
            worker.commit()
            blocker.rollback()

            result = worker.execute(load_sql(f"api/rooms/{operation}"), params).fetchone()
            assert result["room_id"] == room_id
            # Even after execute finishes, the lock lasts until commit/rollback.
            blocker.execute("SET LOCAL lock_timeout='100ms'")
            with pytest.raises(errors.LockNotAvailable):
                blocker.execute(
                    "SELECT room_id FROM lab1.rooms WHERE room_id=%s FOR UPDATE",
                    (room_id,),
                )
            blocker.rollback()
            worker.rollback()
        assert client.get(f"/rooms/{room_id}").json()["room_name"] == "A"
        path = f"/rooms/{room_id}"
        response = (client.put(path, json=payload) if operation == "update"
                    else client.delete(path))
        assert response.status_code == 200, response.text
    finally:
        client.delete(f"/rooms/{room_id}")
        client.delete(f"/rooms/{other['room_id']}")


@pytest.mark.parametrize("entity,key", [
    ("conferences", "9223372036854775807"),
    ("organizations", "9223372036854775807"),
    ("participants", "9223372036854775807"),
    ("rooms", "9223372036854775807"),
    ("sections", "9223372036854775807:1"),
    ("talks", "9223372036854775807"),
])
def test_delete_missing_row_keeps_404(client, entity, key):
    assert client.delete(f"/{entity}/{key}").status_code == 404
