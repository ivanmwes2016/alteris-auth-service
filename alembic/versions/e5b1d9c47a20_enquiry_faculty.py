"""enquiries: the stream or faculty applied for

Revision ID: e5b1d9c47a20
Revises: c2e8a61f4d37
Create Date: 2027-01-01 19:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "e5b1d9c47a20"
down_revision: str | None = "c2e8a61f4d37"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("enquiries", sa.Column("faculty", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("enquiries", "faculty")
