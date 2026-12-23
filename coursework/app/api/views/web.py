"""Entry point for the event management interface."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[1] / "template")
PAGE_PATHS = {"/", "/login", "/register", "/events", "/organizers"}


def render_page(request, name, title, script, private=True):
    return templates.TemplateResponse(
        request=request,
        name=name,
        context={"title": title, "script": script, "private": private},
    )


@router.get("/", response_class=RedirectResponse, include_in_schema=False)
def index():
    return RedirectResponse("/events", status_code=303)


@router.get("/login", response_class=HTMLResponse, include_in_schema=False)
def login_page(request: Request):
    return render_page(request, "login.html", "Вход", "auth", private=False)


@router.get("/register", response_class=HTMLResponse, include_in_schema=False)
def register_page(request: Request):
    return render_page(request, "register.html", "Регистрация", "auth", private=False)


@router.get("/events", response_class=HTMLResponse, include_in_schema=False)
def events_page(request: Request):
    return render_page(request, "events.html", "Мероприятия", "events")


@router.get("/organizers", response_class=HTMLResponse, include_in_schema=False)
def organizations_page(request: Request):
    return render_page(request, "organizations.html", "Организации", "organizations")
