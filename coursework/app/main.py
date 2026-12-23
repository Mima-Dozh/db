"""Conference operations API. OpenAPI: /docs and /openapi.json."""

from pathlib import Path

import psycopg
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .api.views import (
    auth,
    business,
    conferences,
    organizations,
    participants,
    reports,
    rooms,
    sections,
    system,
    talks,
    web,
)
from .common.auth import require_user

app = FastAPI(
    title="Организация конференций",
    version="1.0.0",
    description=(
        "Учебная система. Оплата — запись учебной операции, внешнего эквайринга нет. "
        "CRUD основных сущностей, регистрация, билет, возврат, программа и аналитика."
    ),
)


@app.middleware("http")
async def privacy_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if not request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"
    if request.url.path in web.PAGE_PATHS:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; "
            "base-uri 'self'; form-action 'self'"
        )
    return response


@app.exception_handler(psycopg.Error)
def database_error(request, exc):
    state = exc.sqlstate or ""
    if state == "P0002":
        status, message = 404, "Объект не найден"
    elif state == "42501":
        status, message = 403, "Нет доступа к этим данным"
    elif state.startswith("23") or state in ("40001", "40P01", "55P03"):
        status, message = 409, "Операция конфликтует с данными или бизнес-правилом"
    elif state.startswith("22"):
        status, message = 422, "Недопустимое значение"
    else:
        status, message = 503, "База данных недоступна или операция не выполнена"
    return JSONResponse(
        status_code=status, content={"detail": message, "sqlstate": state}
    )


@app.exception_handler(RequestValidationError)
def validation_error(request: Request, exc):
    # Never echo passwords or other submitted values in validation responses.
    return JSONResponse(
        status_code=422,
        content={
            "detail": [
                {key: error[key] for key in ("loc", "msg", "type")}
                for error in exc.errors()
            ]
        },
    )


# Register the static import path before the dynamic participant key route.
app.include_router(auth.router)
app.include_router(participants.router, dependencies=[Depends(require_user)])
app.include_router(conferences.router, dependencies=[Depends(require_user)])
app.include_router(organizations.router, dependencies=[Depends(require_user)])
app.include_router(rooms.router, dependencies=[Depends(require_user)])
app.include_router(sections.router, dependencies=[Depends(require_user)])
app.include_router(talks.router, dependencies=[Depends(require_user)])
app.include_router(business.router, dependencies=[Depends(require_user)])
app.include_router(reports.router, dependencies=[Depends(require_user)])
app.include_router(system.router)
app.include_router(web.router)
app.mount(
    "/static",
    StaticFiles(directory=Path(__file__).parent / "api" / "template" / "static"),
    name="static",
)
