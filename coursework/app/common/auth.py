"""Authentication and CSRF dependencies for private API routers."""

import secrets
from urllib.parse import urlsplit

from fastapi import HTTPException, Request, Security
from fastapi.security import APIKeyCookie
from starlette.concurrency import run_in_threadpool

from ..api.procedures import auth
from .auth_context import current_user_id

session_cookie = APIKeyCookie(name=auth.COOKIE_NAME, auto_error=False)


def same_origin(request: Request):
    origin = request.headers.get("origin")
    if origin:
        parsed = urlsplit(origin)
        if parsed.scheme != request.url.scheme or parsed.netloc != request.url.netloc:
            raise HTTPException(403, "Запрос с другого сайта запрещён")
    if request.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Запрос с другого сайта запрещён")


def auth_form_request(request: Request):
    same_origin(request)
    # Cross-origin HTML forms cannot send this header; CORS is not enabled.
    if request.headers.get("x-requested-with") != "conference-app":
        raise HTTPException(403, "Отсутствует защитный заголовок запроса")


async def require_user(request: Request, token=Security(session_cookie)):
    identity = await run_in_threadpool(auth.session, token)
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        same_origin(request)
        supplied = request.headers.get("x-csrf-token", "")
        if not secrets.compare_digest(
            supplied.encode(), identity["csrf_token"].encode()
        ):
            raise HTTPException(403, "Обновите страницу и повторите запрос")
    request.state.identity = identity
    marker = current_user_id.set(identity["user"]["user_id"])
    try:
        yield identity
    finally:
        current_user_id.reset(marker)
