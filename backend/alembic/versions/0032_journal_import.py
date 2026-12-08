"""Retain bounded Journal batch/row outcome identities without source content."""
from alembic import op
import sqlalchemy as sa

revision = "0032_journal_import"
down_revision = "0031_agent_record_reference"
branch_labels = None
depends_on = None


def upgrade():
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "journal_import_batches" not in tables:
        op.create_table("journal_import_batches",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("row_count", sa.Integer(), nullable=False),
            sa.CheckConstraint("row_count >= 1 AND row_count <= 20", name="ck_journal_import_row_count"))
        op.create_index("ix_journal_import_batches_user_id", "journal_import_batches", ["user_id"])
    if "journal_import_rows" not in tables:
        op.create_table("journal_import_rows",
            sa.Column("batch_id", sa.String(36), sa.ForeignKey("journal_import_batches.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("row_key", sa.String(64), primary_key=True),
            sa.Column("resource_id", sa.String(36), nullable=False, unique=True),
            sa.Column("record_id", sa.BigInteger(), nullable=False),
            sa.Column("resource_revision", sa.BigInteger(), nullable=False))


def downgrade():
    pass  # Keep original retry/recovery evidence after binary rollback.
