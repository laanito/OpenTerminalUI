"""Retain original domain record IDs in mutation receipts, including after delete."""
from alembic import op
import sqlalchemy as sa

revision = "0031_agent_record_reference"
down_revision = "0030_journal_domain"
branch_labels = None
depends_on = None


def upgrade():
    if "record_id" not in {c["name"] for c in sa.inspect(op.get_bind()).get_columns("agent_mutation_receipts")}:
        op.add_column("agent_mutation_receipts", sa.Column("record_id", sa.BigInteger(), nullable=True))


def downgrade():
    pass  # Preserve original outcome evidence across binary rollback.
