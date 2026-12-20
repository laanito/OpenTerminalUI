"""Retain original zero-opening base-setting outcomes, without financial rewrites."""
from alembic import op
import sqlalchemy as sa

revision = "0038_portfolio_base_currency"
down_revision = "0037_portfolio_currency_repairs"
branch_labels = None
depends_on = None


def upgrade():
    if "portfolio_base_currency_manifests" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table("portfolio_base_currency_manifests",
            sa.Column("id",sa.String(36),primary_key=True),
            sa.Column("user_id",sa.String(36),sa.ForeignKey("users.id",ondelete="CASCADE"),nullable=False),
            sa.Column("portfolio_id",sa.String(36),nullable=False),
            sa.Column("before_currency",sa.String(8),nullable=False),
            sa.Column("after_currency",sa.String(8),nullable=False),
            sa.Column("prior_settings_revision",sa.BigInteger(),nullable=False),
            sa.Column("resulting_settings_revision",sa.BigInteger(),nullable=False),
            sa.Column("reason",sa.String(2000),nullable=False))


def downgrade():
    pass  # Keep original audit and recovery evidence on binary rollback.
