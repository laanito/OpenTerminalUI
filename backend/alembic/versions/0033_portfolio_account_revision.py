"""Add account-settings revision metadata without touching financial values."""
from alembic import op
import sqlalchemy as sa

revision = "0033_portfolio_account_revision"
down_revision = "0032_journal_import"
branch_labels = None
depends_on = None


def upgrade():
    if "revision" not in {c["name"] for c in sa.inspect(op.get_bind()).get_columns("portfolios")}:
        op.add_column("portfolios", sa.Column("revision", sa.BigInteger(), nullable=False, server_default=sa.text("1")))


def downgrade():
    pass  # Keep captured account-settings version evidence on binary rollback.
