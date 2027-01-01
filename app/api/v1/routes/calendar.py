"""
The school calendar. tenant_id always comes from the authenticated user; who
may change events is decided in app/crud/calendar.py.
"""

import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.routes.auth import get_current_user
from app.core.db import get_db
from app.crud import calendar, team
from app.db.models.users import User
from app.db.schemas.calendar import CalendarRead, SchoolEventRead, SchoolEventWrite

router = APIRouter()

Db = Annotated[AsyncSession, Depends(get_db)]


async def _actor(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
) -> team.Actor:
    return await team.get_actor(db, current_user)


Actor = Annotated[team.Actor, Depends(_actor)]


@router.get("", response_model=CalendarRead)
async def get_calendar(db: Db, actor: Actor, start: date, end: date) -> CalendarRead:
    """Any member. Events and no-school days between two dates, and the term dates."""
    return await calendar.read_calendar(db, actor, start=start, end=end)


@router.post("/events", response_model=SchoolEventRead, status_code=status.HTTP_201_CREATED)
async def create_event(payload: SchoolEventWrite, db: Db, actor: Actor) -> SchoolEventRead:
    return await calendar.create_event(db, actor, payload)


@router.put("/events/{event_id}", response_model=SchoolEventRead)
async def update_event(
    event_id: uuid.UUID, payload: SchoolEventWrite, db: Db, actor: Actor
) -> SchoolEventRead:
    return await calendar.update_event(db, actor, event_id, payload)


@router.delete("/events/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(event_id: uuid.UUID, db: Db, actor: Actor) -> Response:
    await calendar.delete_event(db, actor, event_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
