"""Границы длины новых паролей и вход в существующие аккаунты."""

import secrets
import uuid

import pytest

from app.api.procedures.auth import PASSWORDS


@pytest.mark.parametrize("length,status", [(7, 422), (8, 201), (14, 201), (15, 422)])
def test_signup_password_length(anonymous_client, admin, length, status):
    admin.execute("DELETE FROM auth_rate_limits")
    password = secrets.token_hex(8)[:length]
    email = uuid.uuid4().hex + "@example.org"
    response = anonymous_client.post(
        "/auth/register",
        headers={"X-Requested-With": "conference-app"},
        json={"name": "Пароль", "email": email, "password": password},
    )
    assert response.status_code == status, response.text
    assert password not in response.text
    if status == 201:
        response = anonymous_client.post(
            "/auth/login",
            headers={"X-Requested-With": "conference-app"},
            json={"email": email, "password": password},
        )
        assert response.status_code == 200


def test_existing_long_password_still_allows_login(anonymous_client, admin):
    admin.execute("DELETE FROM auth_rate_limits")
    email = uuid.uuid4().hex + "@example.org"
    password = secrets.token_urlsafe(24)
    admin.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
        ("Существующий аккаунт", email, PASSWORDS.hash(password)),
    )
    response = anonymous_client.post(
        "/auth/login",
        headers={"X-Requested-With": "conference-app"},
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    assert response.json()["user"]["email"] == email
