from pydantic import Field

from .base import Input


class Room(Input):
    venue_address: str = Field(min_length=1, max_length=250)
    room_name: str = Field(min_length=1, max_length=80)
    capacity: int = Field(gt=0)
