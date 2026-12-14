"""Add original operation context/outcome metadata without rewriting financial rows."""
from alembic import op
import sqlalchemy as sa

revision = "0035_portfolio_op_manifests"
down_revision = "0034_portfolio_delete_reviews"
branch_labels = None
depends_on = None


def upgrade():
    if "portfolio_operation_manifests" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table("portfolio_operation_manifests",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("portfolio_id", sa.String(36), nullable=False),
            sa.Column("version", sa.BigInteger(), nullable=False),
            sa.Column("type", sa.String(16), nullable=False),
            sa.Column("lot_id", sa.String(64), nullable=False))


def downgrade():
    pass  # Preserve original recovery evidence; no financial rewind.
