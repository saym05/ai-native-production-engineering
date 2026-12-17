"""Add an empty opt-in pilot roster without touching existing users or counters."""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "pilot_members",
        sa.Column(
            "user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("verified_day", sa.Date(), nullable=False),
        sa.Column("returned", sa.Boolean(), nullable=False),
    )
