"""Retained correction outcomes only; no source rewrite or historical backfill."""
from alembic import op
import sqlalchemy as sa

revision = "0043_portfolio_corrections"
down_revision = "0042_portfolio_op_effects"
branch_labels = None
depends_on = None


def upgrade():
    if "portfolio_corrections" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table("portfolio_corrections",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("portfolio_id", sa.String(36), nullable=False),
        sa.Column("operation_id", sa.String(64), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("actor", sa.String(128), nullable=False),
        sa.Column("action", sa.String(8), nullable=False),
        sa.Column("original_transaction_id", sa.String(36), nullable=False),
        sa.Column("replacement_transaction_id", sa.String(36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("source_fingerprint", sa.String(64), nullable=False),
        sa.Column("before_fingerprint", sa.String(64), nullable=False),
        sa.Column("after_fingerprint", sa.String(64), nullable=False),
        sa.Column("reason", sa.String(2000), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("user_id", "operation_id", name="uq_correction_owner_operation"))


def downgrade():
    pass  # Original evidence survives a binary rollback.
