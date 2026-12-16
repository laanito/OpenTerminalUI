"""Add original currency-repair outcomes without rewriting financial sources."""
from alembic import op
import sqlalchemy as sa

revision = "0037_portfolio_currency_repairs"
down_revision = "0036_portfolio_evidence_context"
branch_labels = None
depends_on = None


def upgrade():
    if "portfolio_currency_repair_manifests" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table("portfolio_currency_repair_manifests",
            sa.Column("id",sa.String(36),primary_key=True),
            sa.Column("user_id",sa.String(36),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),
            sa.Column("portfolio_id",sa.String(36),nullable=False),
            sa.Column("source_id",sa.String(36),nullable=False),
            sa.Column("source_kind",sa.String(16),nullable=False),
            *(sa.Column(key,sa.String(8),nullable=True) for key in ("before_currency","after_currency","before_fees_currency","after_fees_currency")),
            sa.Column("reason",sa.String(2000),nullable=False))


def downgrade():
    pass  # Retain original audit and recovery evidence on binary rollback.
