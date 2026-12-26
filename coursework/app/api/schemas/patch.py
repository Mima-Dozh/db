"""Partial request models reuse field constraints; merged records validate fully."""

from copy import deepcopy

from pydantic import create_model

from .base import Input
from .conferences import Conference
from .rooms import Room
from .sections import Section
from .talks import Talk


def partial_model(name, model, excluded=()):
    fields = {}
    for key, source in model.model_fields.items():
        if key in excluded:
            continue
        field = deepcopy(source)
        # Omission is allowed; the original annotation still controls explicit null.
        field.default = None
        fields[key] = (field.annotation, field)
    return create_model(name, __base__=Input, **fields)


ConferencePatch = partial_model("ConferencePatch", Conference)
RoomPatch = partial_model("RoomPatch", Room)
SectionPatch = partial_model("SectionPatch", Section, ("conference_id", "section_no"))
TalkPatch = partial_model("TalkPatch", Talk, ("conference_id", "section_no"))
