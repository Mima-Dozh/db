import os

from fastapi import APIRouter, Depends, Request, Response

from ...common.auth import auth_form_request, require_user
from ..procedures import auth as procedures
from ..schemas.auth import Login, Signup

router = APIRouter(prefix="/auth", tags=["auth"])


def set_session(response, token):
    response.set_cookie(
        procedures.COOKIE_NAME,
        token,
        max_age=procedures.SESSION_SECONDS,
        httponly=True,
        samesite="lax",
        path="/",
        secure=os.environ.get("AUTH_COOKIE_SECURE", "false").lower() == "true",
    )
    response.headers["Cache-Control"] = "no-store"


@router.post("/register", status_code=201, dependencies=[Depends(auth_form_request)])
def register(payload: Signup, request: Request, response: Response):
    procedures.throttle(
        request.client.host if request.client else "unknown", "register"
    )
    token, result = procedures.register(
        payload, request.cookies.get(procedures.COOKIE_NAME)
    )
    set_session(response, token)
    return result


@router.post("/login", dependencies=[Depends(auth_form_request)])
def login(payload: Login, request: Request, response: Response):
    procedures.throttle(request.client.host if request.client else "unknown", "login")
    token, result = procedures.login(
        payload, request.cookies.get(procedures.COOKIE_NAME)
    )
    set_session(response, token)
    return result


@router.get("/me")
def me(response: Response, identity=Depends(require_user)):
    response.headers["Cache-Control"] = "no-store"
    return identity


@router.post("/logout", status_code=204, dependencies=[Depends(require_user)])
def logout(request: Request, response: Response):
    procedures.logout(request.cookies.get(procedures.COOKIE_NAME))
    response.delete_cookie(
        procedures.COOKIE_NAME, path="/", httponly=True, samesite="lax"
    )
    response.headers["Cache-Control"] = "no-store"
