"""viewing lifecycle: completed and no_show bookings

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # A new enum value cannot be used in the transaction that adds it; nothing here uses it.
    op.execute("ALTER TYPE booking_status ADD VALUE IF NOT EXISTS 'completed'")
    op.execute("ALTER TYPE booking_status ADD VALUE IF NOT EXISTS 'no_show'")
    op.add_column("bookings", sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("bookings", "completed_at")  # PostgreSQL cannot drop an enum value
