"""school calendar events

Revision ID: f3a7c52e9b18
Revises: e5b1d9c47a20
Create Date: 2027-01-01 20:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "f3a7c52e9b18"
down_revision: str | None = "e5b1d9c47a20"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    uuid = postgresql.UUID(as_uuid=True)
    now = sa.func.now()
    op.create_table(
        "school_events",
        sa.Column("id", uuid, primary_key=True),
        sa.Column(
            "tenant_id", uuid, sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("starts_at", sa.Time(), nullable=True),
        sa.Column("ends_at", sa.Time(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "created_by", uuid, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=now, nullable=False),
        sa.CheckConstraint(
            "category IN ('event', 'exam', 'meeting')", name="ck_school_event_category"
        ),
        sa.CheckConstraint("ends_on >= starts_on", name="ck_school_event_dates"),
    )
    op.create_index(
        "ix_school_events_tenant_starts_on", "school_events", ["tenant_id", "starts_on"]
    )
    # Only this API (the table's owner) reads it, never Supabase's public data API.
    op.execute("ALTER TABLE school_events ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_table("school_events")
