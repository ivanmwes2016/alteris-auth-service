"""Pydantic schemas for the school calendar. camelCase on the wire."""

import uuid
from datetime import date, time
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from pydantic.alias_generators import to_camel

from app.db.schemas.attendance import NoSchoolDayRead, TermDates

EventCategory = Literal["event", "exam", "meeting"]


class _Camel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class _EventFields(_Camel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    category: EventCategory = "event"
    starts_on: date
    # The last day, included. The same as starts_on for a one-day event.
    ends_on: date
    starts_at: time | None = None
    ends_at: time | None = None
    description: str | None = Field(None, max_length=2000)


class SchoolEventWrite(_EventFields):
    @model_validator(mode="after")
    def _in_order(self) -> "SchoolEventWrite":
        if self.ends_on < self.starts_on:
            raise ValueError("An event can't end before it starts")
        if self.ends_at is not None:
            if self.starts_at is None:
                raise ValueError("Add a start time as well as an end time")
            if self.starts_on == self.ends_on and self.ends_at <= self.starts_at:
                raise ValueError("An event must end after it starts")
        return self


class SchoolEventRead(_EventFields):
    id: uuid.UUID


class CalendarRead(_Camel):
    """Everything on the calendar that touches the dates asked for."""

    can_edit: bool
    events: list[SchoolEventRead]
    no_school_days: list[NoSchoolDayRead]
    # All the school's terms, so the page can say when the next one starts.
    terms: list[TermDates]
