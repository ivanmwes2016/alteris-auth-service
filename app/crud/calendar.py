"""
The school calendar: events, shown with the no-school days and term dates kept
for attendance. Every member of the school can see it; the owner, admins and
head teachers add, change and delete events. Ids from other tenants 404.
"""

import uuid
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.attendance import is_approver
from app.crud.attendance_settings import list_term_dates
from app.crud.team import Actor
from app.db.models.attendance import NoSchoolDay
from app.db.models.calendar import SchoolEvent
from app.db.schemas.attendance import NoSchoolDayRead
from app.db.schemas.calendar import CalendarRead, SchoolEventRead, SchoolEventWrite

MAX_RANGE_DAYS = 400


def can_edit_events(actor: Actor) -> bool:
    """The same people who set no-school days and term dates."""
    return is_approver(is_owner=actor.is_owner, role_name=actor.role_name)


def _require_editor(actor: Actor) -> None:
    if not can_edit_events(actor):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Only the owner, an admin or a head teacher can change the calendar",
        )


async def read_calendar(db: AsyncSession, actor: Actor, *, start: date, end: date) -> CalendarRead:
    if end < start or (end - start).days > MAX_RANGE_DAYS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"Choose a range of up to {MAX_RANGE_DAYS} days",
        )
    events = await db.scalars(
        select(SchoolEvent)
        .where(
            SchoolEvent.tenant_id == actor.tenant_id,
            SchoolEvent.starts_on <= end,
            SchoolEvent.ends_on >= start,
        )
        .order_by(SchoolEvent.starts_on, SchoolEvent.starts_at.nulls_first(), SchoolEvent.title)
    )
    closed = await db.scalars(
        select(NoSchoolDay)
        .where(NoSchoolDay.tenant_id == actor.tenant_id, NoSchoolDay.date.between(start, end))
        .order_by(NoSchoolDay.date)
    )
    return CalendarRead(
        can_edit=can_edit_events(actor),
        events=[SchoolEventRead.model_validate(e) for e in events],
        no_school_days=[NoSchoolDayRead.model_validate(d) for d in closed],
        terms=await list_term_dates(db, actor.tenant_id),
    )


async def _get_event(db: AsyncSession, actor: Actor, event_id: uuid.UUID) -> SchoolEvent:
    event: SchoolEvent | None = await db.scalar(
        select(SchoolEvent).where(
            SchoolEvent.id == event_id, SchoolEvent.tenant_id == actor.tenant_id
        )
    )
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Event not found")
    return event


async def create_event(db: AsyncSession, actor: Actor, data: SchoolEventWrite) -> SchoolEventRead:
    _require_editor(actor)
    event = SchoolEvent(
        tenant_id=actor.tenant_id, created_by=actor.user_id, **data.model_dump(by_alias=False)
    )
    db.add(event)
    await db.flush()
    saved = SchoolEventRead.model_validate(event)
    await db.commit()
    return saved


async def update_event(
    db: AsyncSession, actor: Actor, event_id: uuid.UUID, data: SchoolEventWrite
) -> SchoolEventRead:
    _require_editor(actor)
    event = await _get_event(db, actor, event_id)
    for field, value in data.model_dump(by_alias=False).items():
        setattr(event, field, value)
    saved = SchoolEventRead.model_validate(event)
    await db.commit()
    return saved


async def delete_event(db: AsyncSession, actor: Actor, event_id: uuid.UUID) -> None:
    _require_editor(actor)
    await db.delete(await _get_event(db, actor, event_id))
    await db.commit()
