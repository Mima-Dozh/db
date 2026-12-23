import pytest


@pytest.mark.parametrize("entity", ["payments", "refunds", "tickets"])
def test_finance_requires_login(anonymous_client, entity):
    assert anonymous_client.get(f"/finance/{entity}").status_code == 401


def test_finance_follows_confirmation_and_cancellation(client, scenario):
    cid, pids = scenario
    pid = pids[0]
    assert (
        client.post(
            f"/registrations/{cid}/{pid}/confirm", json={"amount": 100}
        ).status_code
        == 200
    )
    for entity in ("payments", "tickets"):
        rows = client.get(f"/finance/{entity}", params={"limit": 100}).json()
        assert any(
            row["conference_id"] == cid and row["participant_id"] == pid for row in rows
        )
    assert (
        client.post(
            f"/registrations/{cid}/{pid}/cancel", json={"reason": "Тест"}
        ).status_code
        == 200
    )
    refunds = client.get("/finance/refunds", params={"limit": 100}).json()
    assert any(
        row["conference_id"] == cid and row["reason"] == "Тест" for row in refunds
    )
    tickets = client.get("/finance/tickets", params={"limit": 100}).json()
    assert not any(
        row["conference_id"] == cid and row["participant_id"] == pid for row in tickets
    )
    assert client.get("/finance/users").status_code == 422


@pytest.mark.parametrize(
    "entity",
    [
        "participants",
        "rooms",
        "sections",
        "talks",
        "organizations",
        "registrations",
        "finance",
        "reports",
    ],
)
def test_management_pages(anonymous_client, entity):
    response = anonymous_client.get(f"/manage/{entity}")
    assert response.status_code == 200
    assert f'data-entity="{entity}"' in response.text
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
