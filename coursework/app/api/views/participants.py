"""HTTP routes for participants."""

from fastapi import APIRouter, Query

from ..procedures import participants as procedures
from ..schemas import Batch, Participant

router = APIRouter()


@router.post("/participants/import", tags=["import"])
def batch_import(payload: Batch):
    return procedures.batch_import(payload)


@router.get("/participants", tags=["participants"], name="GET_participants")
def list_participants(
    q: str = "",
    sort: str = "participant_id",
    descending: bool = False,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return procedures.list_participants(q, sort, descending, limit, offset)


@router.post(
    "/participants", tags=["participants"], name="POST_participants", status_code=201
)
def create_participant(payload: Participant):
    return procedures.create_participant(payload)


@router.get("/participants/{key}", tags=["participants"], name="GET_participants")
def get_participant(key: str):
    return procedures.get_participant(key)


@router.put("/participants/{key}", tags=["participants"], name="PUT_participants")
def update_participant(key: str, payload: Participant):
    return procedures.update_participant(key, payload)


@router.delete("/participants/{key}", tags=["participants"], name="DELETE_participants")
def delete_participant(key: str):
    return procedures.delete_participant(key)
