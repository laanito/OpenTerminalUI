"""Separate later opening-cash evidence; no legacy financial backfill."""
from alembic import op
import sqlalchemy as sa

revision = "0040_opening_cash_recovery"
down_revision = "0039_portfolio_opening_cash"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    if "portfolio_cash_recoveries" not in inspector.get_table_names():
        op.create_table("portfolio_cash_recoveries",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("portfolio_id", sa.String(36), nullable=False),
            sa.Column("operation_id", sa.String(64), nullable=False),
            sa.Column("request_hash", sa.String(64), nullable=False),
            sa.Column("actor", sa.String(128), nullable=False),
            sa.Column("result_code", sa.String(16), nullable=False),
            sa.Column("prior_id", sa.String(36), nullable=True),
            sa.Column("prior_revision", sa.BigInteger(), nullable=False),
            sa.Column("revision", sa.BigInteger(), nullable=False),
            sa.Column("amount", sa.Float(), nullable=False),
            sa.Column("currency", sa.String(8), nullable=False),
            sa.Column("boundary_date", sa.Date(), nullable=False),
            sa.Column("provenance", sa.String(2000), nullable=False),
            sa.Column("reason", sa.String(2000), nullable=False),
            sa.Column("recorded_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("user_id", "operation_id", name="uq_cash_recovery_owner_operation"))
    if "opening_cash_recovery_id" not in {c["name"] for c in sa.inspect(op.get_bind()).get_columns("portfolios")}:
        op.add_column("portfolios", sa.Column("opening_cash_recovery_id", sa.String(36), nullable=True))


def downgrade():
    pass  # Keep current provenance and original audit on binary rollback.
