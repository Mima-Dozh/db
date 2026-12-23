"""Каталог мероприятий и запись текущего пользователя."""

from ...common.queries import load_sql
from .crud import fetch_row


def list_events(limit, offset):
    return fetch_row(load_sql("api/conferences/catalog"), (limit, offset))["catalog"]


def signup(conference_id):
    return fetch_row(load_sql("api/conferences/signup"), (conference_id,))["signup"]
