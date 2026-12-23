from decimal import Decimal
from typing import List

from pydantic import Field

from .base import Input
from .sections import Section
from .talks import Talk


class Registration(Input):
    conference_id: int = Field(gt=0)
    participant_id: int = Field(gt=0)


class Confirmation(Input):
    amount: Decimal = Field(ge=0, le=1000000, max_digits=10, decimal_places=2)


class Cancellation(Input):
    reason: str = Field(min_length=1, max_length=1000)


class Capacity(Input):
    capacity: int = Field(gt=0)


class Program(Input):
    section: Section
    talks: List[Talk] = Field(min_length=1, max_length=100)
