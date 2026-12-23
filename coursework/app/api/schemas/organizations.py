from typing import Optional

from pydantic import Field, field_validator

from .base import Input


class Organization(Input):
    name: str = Field(min_length=1, max_length=200)
    contact_email: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=254,
        pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",
    )

    @field_validator("contact_email")
    @classmethod
    def lower_email(cls, value):
        return value.lower() if value is not None else None
