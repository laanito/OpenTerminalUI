"""Retained funded-base outcomes only; no financial backfill or new source fields."""
from alembic import op
import sqlalchemy as sa

revision = "0041_portfolio_funded_base"
down_revision = "0040_opening_cash_recovery"
branch_labels = None
depends_on = None


def upgrade():
    if "portfolio_funded_base_changes" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table("portfolio_funded_base_changes",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("portfolio_id", sa.String(36), nullable=False),
        sa.Column("operation_id", sa.String(64), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("actor", sa.String(128), nullable=False),
        sa.Column("result_code", sa.String(16), nullable=False),
        sa.Column("before_currency", sa.String(8), nullable=False),
        sa.Column("after_currency", sa.String(8), nullable=False),
        sa.Column("prior_settings_revision", sa.BigInteger(), nullable=False),
        sa.Column("resulting_settings_revision", sa.BigInteger(), nullable=False),
        sa.Column("source_fingerprint", sa.String(64), nullable=False),
        sa.Column("intent", sa.String(32), nullable=False),
        sa.Column("reason", sa.String(2000), nullable=False),
        sa.Column("opening_amount", sa.Float(), nullable=False),
        sa.Column("origin_status", sa.String(16), nullable=False),
        sa.Column("origin_currency", sa.String(8), nullable=False),
        sa.Column("origin_boundary", sa.Date(), nullable=False),
        sa.Column("evidence_revision", sa.BigInteger(), nullable=True),
        sa.Column("evidence_recorded_at", sa.DateTime(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("user_id", "operation_id", name="uq_funded_base_owner_operation"))


def downgrade():
    pass  # Keep original audit on binary rollback, as with other mutation evidence.
