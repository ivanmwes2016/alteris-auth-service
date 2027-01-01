import uuid
from datetime import date
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.crud import attendance, attendance_settings
from app.db.models.attendance import NoSchoolDay
from app.db.schemas.attendance import NoSchoolDayCreate, NoSchoolDayRead, NoSchoolDayUpdate


def test_a_day_is_the_schools_own_unless_marked_public() -> None:
    # Clients from before the choice existed don't send a kind.
    assert NoSchoolDayCreate.model_validate({"date": "2027-07-14"}).kind == "internal"
    assert NoSchoolDayCreate.model_validate({"date": "2027-06-03", "kind": "public"}).kind == (
        "public"
    )
    with pytest.raises(ValidationError):
        NoSchoolDayCreate.model_validate({"date": "2027-06-03", "kind": "national"})


async def test_adding_a_day_saves_and_returns_its_kind(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(attendance_settings, "require_approver", lambda viewer: None)
    saved: list[NoSchoolDay] = []

    def add(day: NoSchoolDay) -> None:
        day.id = uuid.uuid4()
        saved.append(day)

    db: Any = MagicMock(add=add, commit=AsyncMock())
    viewer: Any = SimpleNamespace(tenant_id=uuid.uuid4(), user_id=uuid.uuid4())
    data = NoSchoolDayCreate(date=date(2027, 6, 3), reason="Martyrs' Day", kind="public")

    read: NoSchoolDayRead = await attendance_settings.add_no_school_day(db, viewer, data)

    assert saved[0].kind == "public"
    assert read.model_dump(by_alias=True)["kind"] == "public"


@pytest.mark.parametrize(
    ("kind", "reason", "expected"),
    [
        ("internal", "Staff training", False),
        ("public", "Christmas Day", False),
        ("public", "New Year's Day (observed)", False),
        ("public", "Maulid / Independence Day", False),
        ("public", "Martyrs' Day", None),
        ("public", "Day after New Year's Day", None),
        ("public", None, None),
    ],
)
def test_only_the_main_holidays_start_without_school(
    kind: str, reason: str | None, expected: bool | None
) -> None:
    assert attendance_settings.default_school_open(kind, reason) is expected


def _saved(kind: str) -> Any:
    day = NoSchoolDay(id=uuid.uuid4(), date=date(2027, 6, 3), kind=kind)
    return day, MagicMock(scalar=AsyncMock(return_value=day), commit=AsyncMock())


@pytest.mark.parametrize("choice", [True, False, None])
async def test_the_school_decides_on_a_public_holiday(
    choice: bool | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(attendance_settings, "require_approver", lambda viewer: None)
    day, db = _saved("public")
    viewer: Any = SimpleNamespace(tenant_id=uuid.uuid4())
    read = await attendance_settings.set_school_open(
        db, viewer, day.id, NoSchoolDayUpdate(school_open=choice)
    )
    assert (day.school_open, read.school_open) == (choice, choice)


async def test_a_closure_never_has_school(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(attendance_settings, "require_approver", lambda viewer: None)
    day, db = _saved("internal")
    viewer: Any = SimpleNamespace(tenant_id=uuid.uuid4())
    with pytest.raises(HTTPException) as refused:
        await attendance_settings.set_school_open(
            db, viewer, day.id, NoSchoolDayUpdate(school_open=True)
        )
    assert refused.value.status_code == 422
    # Saved by a server from before the choice existed.
    assert NoSchoolDayRead.model_validate(day).school_open is False


async def test_only_approvers_decide() -> None:
    _, db = _saved("public")
    viewer: Any = SimpleNamespace(tenant_id=uuid.uuid4(), approver=False)
    with pytest.raises(HTTPException) as refused:
        await attendance_settings.set_school_open(
            db, viewer, uuid.uuid4(), NoSchoolDayUpdate(school_open=True)
        )
    assert refused.value.status_code == 403


def test_an_undecided_holiday_expects_nothing_but_isnt_called_no_school() -> None:
    assert "school_open IS false" in str(attendance.no_school_that_day())
    assert "school_open IS NOT true" in str(attendance.nothing_expected_that_day())
