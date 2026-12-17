"""Optional contact name and phone number that a lister publishes on their listing.

The number 0010 is taken by the pilot analytics migration in PR #174, which is not merged yet.
"""

import sqlalchemy as sa
from alembic import op

revision = "0011"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("listings", sa.Column("contact_name", sa.String(80), nullable=True))
    op.add_column("listings", sa.Column("contact_phone", sa.String(16), nullable=True))


def downgrade() -> None:
    op.drop_column("listings", "contact_phone")
    op.drop_column("listings", "contact_name")
