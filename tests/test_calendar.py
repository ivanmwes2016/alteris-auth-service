import uuid
from datetime import date, time
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.crud import calendar
from app.crud.team import Actor
from app.db.models.attendance import NoSchoolDay
from app.db.models.calendar import SchoolEvent
from app.db.schemas.calendar import SchoolEventWrite

BODY = {"title": " Sports day ", "startsOn": "2027-03-12", "endsOn": "2027-03-12"}


def actor(role: str = "admin", *, owner: bool = False) -> Actor:
    return Actor(user_id=uuid.uuid4(), tenant_id=uuid.uuid4(), role_name=role, is_owner=owner)


def write(**changes: Any) -> SchoolEventWrite:
    return SchoolEventWrite.model_validate(BODY | changes)


def test_an_event_needs_a_title_and_dates_and_times_in_order() -> None:
    assert write().title == "Sports day"
    assert write().category == "event"
    # Over several days, the last day's end can be earlier than the first day's start.
    write(endsOn="2027-03-13", startsAt="18:00", endsAt="09:00")
    bad: list[dict[str, str]] = [
        {"title": "  "},
        {"category": "holiday"},
        {"endsOn": "2027-03-11"},
        {"endsAt": "10:00"},
        {"startsAt": "10:00", "endsAt": "10:00"},
    ]
    for changes in bad:
        with pytest.raises(ValidationError):
            write(**changes)


@pytest.mark.parametrize("role", ["teacher", "bursar", "nurse", "admissions_officer"])
async def test_other_roles_see_the_calendar_but_cant_change_it(
    role: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(calendar, "list_term_dates", AsyncMock(return_value=[]))
    db: Any = MagicMock(scalars=AsyncMock(return_value=[]), commit=AsyncMock())
    who = actor(role)
    read = await calendar.read_calendar(db, who, start=date(2027, 3, 1), end=date(2027, 3, 31))
    assert not read.can_edit
    for change in (
        calendar.create_event(db, who, write()),
        calendar.update_event(db, who, uuid.uuid4(), write()),
        calendar.delete_event(db, who, uuid.uuid4()),
    ):
        with pytest.raises(HTTPException) as refused:
            await change
        assert refused.value.status_code == 403
    db.commit.assert_not_awaited()


async def test_the_calendar_has_events_and_no_school_days(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(calendar, "list_term_dates", AsyncMock(return_value=[]))
    day = date(2027, 3, 8)
    event = SchoolEvent(id=uuid.uuid4(), title="Exams", category="exam", starts_on=day, ends_on=day)
    closed = NoSchoolDay(id=uuid.uuid4(), date=day, reason="Women's Day", kind="public")
    db: Any = MagicMock(scalars=AsyncMock(side_effect=[[event], [closed]]))

    read = await calendar.read_calendar(
        db, actor("head_teacher"), start=date(2027, 3, 1), end=date(2027, 3, 31)
    )

    body = read.model_dump(by_alias=True, mode="json")
    assert body["canEdit"] is True
    assert body["events"][0]["startsOn"] == "2027-03-08"
    assert body["noSchoolDays"][0] | {"id": ""} == {
        "id": "",
        "date": "2027-03-08",
        "reason": "Women's Day",
        "kind": "public",
        "schoolOpen": None,
    }


async def test_the_range_is_limited() -> None:
    db: Any = MagicMock()
    for end in (date(2026, 12, 31), date(2029, 1, 1)):
        with pytest.raises(HTTPException) as refused:
            await calendar.read_calendar(db, actor(), start=date(2027, 1, 1), end=end)
        assert refused.value.status_code == 422


async def test_an_editor_adds_changes_and_deletes_events() -> None:
    saved: list[SchoolEvent] = []

    def add(event: SchoolEvent) -> None:
        event.id = uuid.uuid4()
        saved.append(event)

    db: Any = MagicMock(add=add, flush=AsyncMock(), commit=AsyncMock(), delete=AsyncMock())
    who = actor("teacher", owner=True)
    created = await calendar.create_event(db, who, write(startsAt="09:00"))
    event = saved[0]
    assert (event.tenant_id, event.created_by) == (who.tenant_id, who.user_id)
    assert created.starts_at == time(9)

    db.scalar = AsyncMock(return_value=event)
    updated = await calendar.update_event(db, who, event.id, write(title="Gala"))
    assert (updated.title, event.title, event.starts_at) == ("Gala", "Gala", None)
    await calendar.delete_event(db, who, event.id)
    db.delete.assert_awaited_once_with(event)


async def test_another_schools_event_is_not_found() -> None:
    db: Any = MagicMock(scalar=AsyncMock(return_value=None), commit=AsyncMock())
    who = actor()
    with pytest.raises(HTTPException) as missing:
        await calendar.update_event(db, who, uuid.uuid4(), write())
    assert missing.value.status_code == 404
    query = str(db.scalar.call_args.args[0])
    assert "school_events.tenant_id =" in query
