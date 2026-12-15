"""Mark invented demonstration listings, so they can be shown as such or kept out of production."""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

DEMO_OWNER = "demo-catalogue@turaq.invalid"


def upgrade() -> None:
    op.add_column(
        "listings", sa.Column("is_demo", sa.Boolean(), nullable=False, server_default="false")
    )
    # The demonstration catalogue so far belongs to one reserved account.
    op.execute(
        sa.text(
            "UPDATE listings SET is_demo = true "
            "WHERE owner_id IN (SELECT id FROM users WHERE email = :email)"
        ).bindparams(email=DEMO_OWNER)
    )
