from datetime import date, datetime, time
from decimal import Decimal
from typing import Optional

from pydantic import Field, field_validator, model_validator

from .base import Input


class Conference(Input):
    title: str = Field(min_length=1, max_length=200)
    starts_on: date
    ends_on: date
    description: Optional[str] = Field(default=None, min_length=1, max_length=10000)
    venue_address: Optional[str] = Field(default=None, min_length=1, max_length=250)
    capacity: Optional[int] = Field(default=None, gt=0, le=2147483647)
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    registration_fee: Decimal = Field(
        default=0, ge=0, le=1000000, max_digits=10, decimal_places=2
    )
    organization_id: Optional[int] = Field(default=None, gt=0)

    @field_validator("start_time", "end_time")
    @classmethod
    def local_time(cls, value):
        if value is not None and value.tzinfo is not None:
            raise ValueError("Укажите местное время без часового пояса")
        return value

    @model_validator(mode="after")
    def valid_time_range(self):
        if (self.start_time is None) != (self.end_time is None):
            raise ValueError("Укажите время начала и окончания вместе")
        if self.start_time is not None and self.end_time is not None:
            start = datetime.combine(self.starts_on, self.start_time)
            end = datetime.combine(self.ends_on, self.end_time)
            if end <= start:
                raise ValueError("Окончание конференции должно быть позже начала")
        return self
