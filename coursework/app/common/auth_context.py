"""Request-local identity; never obtained from a payload or query parameter."""

from contextvars import ContextVar

current_user_id = ContextVar("current_user_id", default=None)
