"""HTTP routes for business."""

from typing import Optional

from fastapi import APIRouter, Query

from ..procedures import business as procedures
from ..schemas import Cancellation, Capacity, Confirmation, Program, Registration

router = APIRouter()


@router.post("/registrations", status_code=201, tags=["conferences"])
def register(payload: Registration):
    return procedures.register(payload)


@router.get("/registrations", tags=["conferences"])
def registrations(
    conference_id: Optional[int] = None,
    status: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return procedures.registrations(conference_id, status, limit, offset)


@router.post("/registrations/{cid}/{pid}/confirm", tags=["conferences"])
def confirm(cid: int, pid: int, payload: Confirmation):
    return procedures.confirm(cid, pid, payload)


@router.post("/registrations/{cid}/{pid}/cancel", tags=["conferences"])
def cancel(cid: int, pid: int, payload: Cancellation):
    return procedures.cancel(cid, pid, payload)


@router.put("/conferences/{cid}/capacity", tags=["conferences"])
def capacity(cid: int, payload: Capacity):
    return procedures.capacity(cid, payload)


@router.post("/program", tags=["conferences"], status_code=201)
def program(payload: Program):
    return procedures.program(payload)
