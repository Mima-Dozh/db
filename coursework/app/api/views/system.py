"""HTTP routes for system."""

from fastapi import APIRouter

from ..procedures import system as procedures

router = APIRouter()


@router.get("/health", tags=["system"])
def health():
    return procedures.health()
