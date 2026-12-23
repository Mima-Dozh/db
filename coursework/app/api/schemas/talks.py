from pydantic import Field

from .base import Input


class Talk(Input):
    conference_id: int = Field(gt=0)
    section_no: int = Field(gt=0)
    speaker_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=250)
    duration_minutes: int = Field(ge=5, le=180)
