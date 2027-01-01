"""academic year: clear years saved before it became automatic

NULL now means "follow the calendar year". Years saved up to 2026 were only the year
at the time of saving, so they would hold schools back in 2026.

Revision ID: b7d5f3a30c94
Revises: a6c4e2f19b83
Create Date: 2027-01-01 12:00:00.000000

"""

from collections.abc import Sequence

from alembic import op

revision: str = "b7d5f3a30c94"
down_revision: str | None = "a6c4e2f19b83"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("UPDATE academic_term_settings SET current_year = NULL WHERE current_year <= 2026")


def downgrade() -> None:
    # The cleared years aren't kept; NULL is valid in the earlier schema too.
    pass
