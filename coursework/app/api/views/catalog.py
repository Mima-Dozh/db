"""Ручки страницы записи на мероприятия."""

from fastapi import APIRouter, Path, Query

from ..procedures import catalog

router = APIRouter(prefix="/catalog", tags=["conferences"])


@router.get("/events")
def events(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0)):
    return catalog.list_events(limit, offset)


@router.post("/events/{conference_id}/signup")
def signup(conference_id: int = Path(gt=0)):
    return catalog.signup(conference_id)
