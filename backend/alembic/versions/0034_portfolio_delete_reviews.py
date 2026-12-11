"""Add bounded deletion-review metadata; preserve all account and financial data."""
from alembic import op
import sqlalchemy as sa

revision = "0034_portfolio_delete_reviews"
down_revision = "0033_portfolio_account_revision"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if "portfolio_delete_reviews" not in sa.inspect(bind).get_table_names():
        op.create_table("portfolio_delete_reviews",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("portfolio_id", sa.String(36), nullable=False),
            sa.Column("settings_revision", sa.BigInteger(), nullable=False),
            sa.Column("source_fingerprint", sa.String(64), nullable=False),
            sa.Column("fingerprint_version", sa.BigInteger(), nullable=False),
            sa.Column("holdings_count", sa.BigInteger(), nullable=False),
            sa.Column("transactions_count", sa.BigInteger(), nullable=False),
            sa.Column("created_at", sa.BigInteger(), nullable=False),
            sa.Column("expires_at", sa.BigInteger(), nullable=False),
            sa.Column("used_at", sa.BigInteger(), nullable=True))
    if "ix_portfolio_delete_reviews_owner_expiry" not in {i["name"] for i in sa.inspect(bind).get_indexes("portfolio_delete_reviews")}:
        op.create_index("ix_portfolio_delete_reviews_owner_expiry", "portfolio_delete_reviews", ["user_id", "expires_at"])


def downgrade():
    pass  # Preserve review/retry evidence on binary rollback; no financial rewind.
