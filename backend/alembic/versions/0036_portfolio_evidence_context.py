"""Retain repair authority metadata without changing existing financial records."""
from alembic import op
import sqlalchemy as sa

revision = "0036_portfolio_evidence_context"
down_revision = "0035_portfolio_op_manifests"
branch_labels = None
depends_on = None


def upgrade():
    if "portfolio_evidence_repair_contexts" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table("portfolio_evidence_repair_contexts",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("portfolio_id", sa.String(36), nullable=False))


def downgrade():
    pass  # Keep original authority/recovery metadata on binary rollback.
