"""no-school days: public holiday or the school's own closure

Days already saved count as the school's own, except those named after a public
holiday offered in the School Hub's list.

Revision ID: c2e8a61f4d37
Revises: b7d5f3a30c94
Create Date: 2027-01-01 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "c2e8a61f4d37"
down_revision: str | None = "b7d5f3a30c94"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PUBLIC_HOLIDAYS = [
    "New Year's Day",
    "Day after New Year's Day",
    "Good Friday",
    "Easter Monday",
    "Family Day",
    "Labour Day",
    "Workers' Day",
    "Christmas Day",
    "Boxing Day",
    "Day of Goodwill",
    "Eid al-Fitr",
    "Eid al-Adha",
    "Maulid (Prophet's Birthday)",
    "Shaqq Day",
    "NRM Liberation Day",
    "Archbishop Janani Luwum Day",
    "International Women's Day",
    "Martyrs' Day",
    "Martyrs Day",
    "National Heroes' Day",
    "Heroes' Day",
    "Independence Day",
    "Madaraka Day",
    "Mazingira Day",
    "Mashujaa Day",
    "Jamhuri Day",
    "Zanzibar Revolution Day",
    "Karume Day",
    "Union Day",
    "Saba Saba Day",
    "Nane Nane Day",
    "Nyerere Day",
    "Genocide Memorial Day",
    "Liberation Day",
    "Umuganura Day",
    "Assumption Day",
    "Democracy Day",
    "Constitution Day",
    "Republic Day",
    "Founder's Day",
    "Farmers' Day",
    "Human Rights Day",
    "Freedom Day",
    "Youth Day",
    "National Women's Day",
    "Heritage Day",
    "Day of Reconciliation",
]


def upgrade() -> None:
    op.add_column(
        "no_school_days",
        sa.Column("kind", sa.String(), nullable=False, server_default="internal"),
    )
    op.create_check_constraint(
        "ck_no_school_day_kind", "no_school_days", "kind IN ('public', 'internal')"
    )
    days = sa.table("no_school_days", sa.column("kind", sa.String), sa.column("reason", sa.Text))
    # A holiday moved to Monday is saved as "<name> (observed)".
    name = sa.func.replace(sa.func.lower(sa.func.trim(days.c.reason)), " (observed)", "")
    op.execute(
        days.update().where(name.in_([h.lower() for h in PUBLIC_HOLIDAYS])).values(kind="public")
    )


def downgrade() -> None:
    op.drop_constraint("ck_no_school_day_kind", "no_school_days", type_="check")
    op.drop_column("no_school_days", "kind")
