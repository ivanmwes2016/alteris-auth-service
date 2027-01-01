"""no-school days: whether school runs on a public holiday

Some schools teach on public holidays, so each one is the school's choice:
open, closed, or not decided yet (NULL). The holidays nearly every school
takes start as closed; the school's own closures always are.

Revision ID: a9d4e7b16c52
Revises: f3a7c52e9b18
Create Date: 2027-01-01 21:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "a9d4e7b16c52"
down_revision: str | None = "f3a7c52e9b18"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CLOSED_BY_DEFAULT = ["new year's day", "independence day", "christmas day", "boxing day"]


def upgrade() -> None:
    op.add_column("no_school_days", sa.Column("school_open", sa.Boolean(), nullable=True))
    days = sa.table(
        "no_school_days",
        sa.column("kind", sa.String),
        sa.column("reason", sa.Text),
        sa.column("school_open", sa.Boolean),
    )
    # Holidays that share a date are saved as "A / B", and ones moved to Monday as "A (observed)".
    names = sa.func.string_to_array(
        sa.func.replace(sa.func.lower(sa.func.trim(days.c.reason)), " (observed)", ""), " / "
    )
    op.execute(
        days.update()
        .where(
            sa.or_(
                days.c.kind == "internal",
                *(sa.literal(name) == sa.any_(names) for name in CLOSED_BY_DEFAULT),
            )
        )
        .values(school_open=False)
    )


def downgrade() -> None:
    op.drop_column("no_school_days", "school_open")
