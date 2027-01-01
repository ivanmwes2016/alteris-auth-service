import uuid
from datetime import date
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import ValidationError

from app.crud import attendance_settings
from app.db.models.attendance import NoSchoolDay
from app.db.schemas.attendance import NoSchoolDayCreate, NoSchoolDayRead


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
