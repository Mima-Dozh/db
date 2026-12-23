"""HTTP routes for reports."""

from fastapi import APIRouter, Query

from ..procedures import reports as procedures

router = APIRouter()


@router.get("/reports", tags=["reports"])
def reports():
    return procedures.reports()


@router.get("/reports/{name}", tags=["reports"])
def report(
    name: str, limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)
):
    return procedures.report(name, limit, offset)


@router.post("/sales/refresh", tags=["reports"])
def refresh():
    return procedures.refresh()


@router.get("/sales", tags=["reports"])
def sales(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)):
    return procedures.sales(limit, offset)
