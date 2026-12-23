from typing import List, Optional

from pydantic import Field, field_validator

from .base import Input


class Participant(Input):
    full_name: str = Field(min_length=1, max_length=150)
    email: str = Field(
        min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$"
    )
    organization: Optional[str] = Field(default=None, min_length=1, max_length=200)

    @field_validator("email")
    @classmethod
    def lower_email(cls, value):
        return value.lower()


class Batch(Input):
    rows: List[dict] = Field(min_length=1, max_length=500)
