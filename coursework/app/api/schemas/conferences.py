from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import Field

from .base import Input


class Conference(Input):
    title: str = Field(min_length=1, max_length=200)
    starts_on: date
    ends_on: date
    registration_fee: Decimal = Field(
        default=0, ge=0, le=1000000, max_digits=10, decimal_places=2
    )
    organization_id: Optional[int] = Field(default=None, gt=0)
