"""Preserve new-account opening-cash evidence; never infer legacy history."""
from alembic import op
import sqlalchemy as sa

revision = "0039_portfolio_opening_cash"
down_revision = "0038_portfolio_base_currency"
branch_labels = None
depends_on = None


def upgrade():
    existing = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("portfolios")}
    for column in (
        sa.Column("opening_cash_recorded_amount", sa.Float(), nullable=True),
        sa.Column("opening_cash_recorded_currency", sa.String(8), nullable=True),
        sa.Column("opening_cash_recorded_at", sa.DateTime(), nullable=True),
    ):
        if column.name not in existing:
            op.add_column("portfolios", column)


def downgrade():
    pass  # Preserve creation evidence through binary rollback.
