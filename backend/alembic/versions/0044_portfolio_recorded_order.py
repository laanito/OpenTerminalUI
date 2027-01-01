"""Reserve recorded-order provenance without enrolling any account."""
from alembic import op
import sqlalchemy as sa

revision = "0044_portfolio_recorded_order"
down_revision = "0043_portfolio_corrections"
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    for table in ("portfolios", "portfolio_holdings", "portfolio_transactions"):
        existing = {column["name"] for column in inspector.get_columns(table)}
        fields = (("order_profile", sa.Integer()),) if table == "portfolios" else (
            ("original_id", sa.String(36)), ("original_created_at", sa.String(40)))
        for name, kind in fields:
            if name not in existing:
                op.add_column(table, sa.Column(name, kind, nullable=True))


def downgrade():
    pass  # Never discard provenance on binary rollback.
