"""Создание программы в SQL сохраняет атомарность и формат ответа API."""


def test_program_rolls_back_after_mismatched_talk(client, admin, scenario):
    cid, (pid, _) = scenario
    room = client.post(
        "/rooms",
        json={"venue_address": "SQL program", "room_name": "A", "capacity": 10},
    ).json()
    section = {
        "conference_id": cid,
        "section_no": 1,
        "title": "Программа",
        "room_id": room["room_id"],
        "starts_at": "2028-01-01T10:00:00+03:00",
        "ends_at": "2028-01-01T11:00:00+03:00",
    }
    talk = {
        "conference_id": cid,
        "section_no": 1,
        "speaker_id": pid,
        "title": "Первый доклад",
        "duration_minutes": 10,
    }
    response = client.post(
        "/program",
        json={"section": section, "talks": [talk, {**talk, "section_no": 2}]},
    )
    assert response.status_code == 422
    assert response.json() == {"detail": "Доклад относится к другой секции"}
    for table in ("sections", "talks"):
        assert (
            admin.execute(
                f"SELECT count(*) FROM lab1.{table} WHERE conference_id=%s", (cid,)
            ).fetchone()[0]
            == 0
        )

    response = client.post(
        "/program",
        json={"section": section, "talks": [talk, {**talk, "title": "Второй доклад"}]},
    )
    assert response.status_code == 201, response.text
    result = response.json()
    assert result["section"]["conference_id"] == cid
    assert [row["title"] for row in result["talks"]] == [
        "Первый доклад",
        "Второй доклад",
    ]
    for row in result["talks"]:
        assert client.get(f"/talks/{row['talk_id']}").json() == row
    assert client.get(f"/sections/{cid}:1").json() == result["section"]


def test_business_missing_objects_keep_error_messages(client, scenario):
    cid, (pid, _) = scenario
    response = client.put(
        "/conferences/9223372036854775807/capacity", json={"capacity": 10}
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Конференция не найдена"}
    response = client.post(
        "/registrations",
        json={"conference_id": cid, "participant_id": 9223372036854775807},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Участник не найден"}
    response = client.post(
        f"/registrations/{cid}/9223372036854775807/confirm", json={"amount": 100}
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Регистрация не найдена"}
