from datetime import datetime

from pydantic import Field, field_validator

from .base import Input


class Section(Input):
    conference_id: int = Field(gt=0)
    section_no: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=150)
    room_id: int = Field(gt=0)
    starts_at: datetime
    ends_at: datetime

    @field_validator("starts_at", "ends_at")
    @classmethod
    def aware(cls, value):
        if value.tzinfo is None:
            raise ValueError("Укажите часовой пояс")
        return value
