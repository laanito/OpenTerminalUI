"""Retain private reconciliation evidence without enrolling any accounts."""
from alembic import op
import sqlalchemy as sa

revision = "0045_portfolio_reconciliation"
down_revision = "0044_portfolio_recorded_order"
branch_labels = None
depends_on = None


def upgrade():
    if "portfolio_reconciliations" in sa.inspect(op.get_bind()).get_table_names():
        return
    op.create_table("portfolio_reconciliations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("portfolio_id", sa.String(36), nullable=False),
        sa.Column("operation_id", sa.String(64), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("actor_client_id", sa.String(128), nullable=False),
        sa.Column("actor_grant_id", sa.String(36), nullable=False),
        sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("recorded_at", sa.BigInteger(), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.UniqueConstraint("user_id", "operation_id", name="uq_reconciliation_owner_operation"))


def downgrade():
    pass  # A binary rollback must preserve owner-retained outcomes.
