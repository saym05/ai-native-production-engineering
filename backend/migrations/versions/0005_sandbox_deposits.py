"""sandbox deposit escrow with an append-only event log

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

STATES = (
    "initiated",
    "held",
    "released_to_lister",
    "refunded_to_renter",
    "disputed",
    "resolved",
)


def upgrade() -> None:
    op.create_table(
        "deposits",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("booking_id", sa.Integer(), nullable=False),
        sa.Column("amount_kzt", sa.Integer(), nullable=False),
        sa.Column("state", sa.Enum(*STATES, name="deposit_state"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount_kzt > 0", name="ck_deposit_amount"),
        sa.ForeignKeyConstraint(["booking_id"], ["bookings.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("booking_id"),
    )
    side = postgresql.ENUM("renter", "lister", name="booking_side", create_type=False)
    op.create_table(
        "deposit_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("deposit_id", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("from_state", sa.String(length=20), nullable=True),
        sa.Column("to_state", sa.String(length=20), nullable=False),
        sa.Column("actor_side", side, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["deposit_id"], ["deposits.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("deposit_id", "idempotency_key", name="uq_deposit_event_key"),
    )
    op.execute(
        "CREATE FUNCTION deposit_events_append_only() RETURNS trigger LANGUAGE plpgsql AS "
        "$$ BEGIN RAISE EXCEPTION 'deposit_events is append-only'; END $$"
    )
    op.execute(
        "CREATE TRIGGER deposit_events_no_rewrite BEFORE UPDATE OR DELETE ON deposit_events "
        "FOR EACH ROW EXECUTE FUNCTION deposit_events_append_only()"
    )


def downgrade() -> None:
    op.drop_table("deposit_events")
    op.drop_table("deposits")
    op.execute("DROP FUNCTION deposit_events_append_only()")
    sa.Enum(name="deposit_state").drop(op.get_bind())
