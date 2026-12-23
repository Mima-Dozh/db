"""Account registration, Argon2 passwords and revocable opaque sessions."""

import hashlib
import secrets

import psycopg
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import HTTPException

from ...common.database import connect
from ...common.queries import load_sql

PASSWORDS = PasswordHasher()
DUMMY_HASH = PASSWORDS.hash(secrets.token_urlsafe(32))
SESSION_SECONDS = 12 * 60 * 60
COOKIE_NAME = "conference_session"
MAX_AUTH_ATTEMPTS = 30


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def throttle(client_host, action):
    key = digest(action + ":" + client_host)
    with connect() as conn:
        conn.execute(load_sql("queries/auth/delete_old_limits"))
        row = conn.execute(
            load_sql("queries/auth/record_attempt"),
            (key,),
        ).fetchone()
    if row["attempts"] > MAX_AUTH_ATTEMPTS:
        raise HTTPException(
            429,
            "Слишком много попыток. Попробуйте через 15 минут.",
            headers={"Retry-After": "900"},
        )


def new_session(conn, user, old_token=None):
    if old_token:
        conn.execute(load_sql("queries/auth/delete_session"), (digest(old_token),))
    conn.execute(load_sql("queries/auth/delete_expired_sessions"))
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    conn.execute(
        load_sql("queries/auth/create_session"),
        (digest(token), user["user_id"], csrf, SESSION_SECONDS),
    )
    return token, {
        "user": {key: user[key] for key in ("user_id", "name", "email")},
        "csrf_token": csrf,
    }


def register(payload, old_token=None):
    password_hash = PASSWORDS.hash(payload.password.get_secret_value())
    try:
        with connect() as conn:
            user = conn.execute(
                load_sql("queries/auth/create_user"),
                (payload.name, payload.email, password_hash),
            ).fetchone()
            return new_session(conn, user, old_token)
    except psycopg.errors.UniqueViolation:
        raise HTTPException(
            409, "Этот email уже зарегистрирован. Войдите в аккаунт."
        ) from None


def login(payload, old_token=None):
    with connect() as conn:
        user = conn.execute(
            load_sql("queries/auth/find_user"),
            (payload.email,),
        ).fetchone()
    try:
        PASSWORDS.verify(
            user["password_hash"] if user else DUMMY_HASH,
            payload.password.get_secret_value(),
        )
    except (VerificationError, InvalidHashError):
        raise HTTPException(401, "Неверный email или пароль") from None
    if user is None:
        raise HTTPException(401, "Неверный email или пароль")
    with connect() as conn:
        if PASSWORDS.check_needs_rehash(user["password_hash"]):
            conn.execute(
                load_sql("queries/auth/update_password"),
                (PASSWORDS.hash(payload.password.get_secret_value()), user["user_id"]),
            )
        return new_session(conn, user, old_token)


def session(token):
    if not token or len(token) > 256:
        raise HTTPException(401, "Войдите в аккаунт")
    with connect() as conn:
        row = conn.execute(
            load_sql("queries/auth/find_session"),
            (digest(token),),
        ).fetchone()
    if row is None:
        raise HTTPException(401, "Сессия истекла. Войдите снова.")
    return {
        "user": {key: row[key] for key in ("user_id", "name", "email")},
        "csrf_token": row["csrf_token"],
    }


def logout(token):
    if token:
        with connect() as conn:
            conn.execute(load_sql("queries/auth/delete_session"), (digest(token),))
