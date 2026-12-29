"""Retained operation effect metadata only; no source backfill/rewrite."""
from alembic import op
import sqlalchemy as sa

revision = "0042_portfolio_op_effects"
down_revision = "0041_portfolio_funded_base"
branch_labels = None
depends_on = None


def upgrade():
    if "portfolio_operation_effects" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table("portfolio_operation_effects",
        sa.Column("transaction_id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("portfolio_id", sa.String(36), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("before_fingerprint", sa.String(64), nullable=True),
        sa.Column("after_fingerprint", sa.String(64), nullable=True),
        sa.Column("payload_json", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(), nullable=False))


def downgrade():
    pass  # Preserve original private evidence on binary rollback.
