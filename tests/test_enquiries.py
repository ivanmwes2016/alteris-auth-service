import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.api.v1.routes import enquiries
from app.api.v1.routes.enquiries import EnquiryPayload
from app.db.models.enquiries import Enquiry

BODY = {
    "tenant_id": str(uuid.uuid4()),
    "name": "Jane",
    "class_applied": "S.1",
    "parent": "",
    "phone": "",
    "email": "",
    "stage": "new_enquiry",
    "officer": "Ada",
    "previous_school": "",
    "notes": "",
}


@pytest.fixture(autouse=True)
def _signed_in(monkeypatch: pytest.MonkeyPatch) -> None:
    member = SimpleNamespace(tenant_id=uuid.uuid4())
    monkeypatch.setattr(enquiries, "get_current_member", AsyncMock(return_value=member))
    monkeypatch.setattr(enquiries.rate_limit, "enforce", AsyncMock())
    monkeypatch.setattr(enquiries.rate_limit, "client_ip", lambda request: "127.0.0.1")


@pytest.mark.parametrize(("sent", "saved"), [({"faculty": "East"}, "East"), ({}, None)])
async def test_a_new_enquiry_keeps_its_stream(sent: dict[str, str], saved: str | None) -> None:
    db: Any = MagicMock(commit=AsyncMock(), refresh=AsyncMock())
    request: Any = None
    await enquiries.create_enquiry(EnquiryPayload.model_validate(BODY | sent), request, db)
    assert db.add.call_args.args[0].faculty == saved


async def test_the_stream_is_listed_and_survives_an_update_without_one() -> None:
    enquiry = Enquiry(
        **(BODY | {"tenant_id": uuid.uuid4()}),
        id=uuid.uuid4(),
        faculty="East",
        created_at=datetime.now(UTC),
    )
    result = MagicMock()
    result.scalars.return_value.all.return_value = [enquiry]
    result.scalar_one_or_none.return_value = enquiry
    db: Any = MagicMock(
        execute=AsyncMock(return_value=result), commit=AsyncMock(), refresh=AsyncMock()
    )
    user: Any = None

    assert [e.faculty for e in await enquiries.list_enquiries(db, user)] == ["East"]
    await enquiries.patch_inquiry(enquiry.id, EnquiryPayload.model_validate(BODY), db, user)
    assert enquiry.faculty == "East"
    await enquiries.patch_inquiry(
        enquiry.id, EnquiryPayload.model_validate(BODY | {"faculty": None}), db, user
    )
    assert enquiry.faculty is None
