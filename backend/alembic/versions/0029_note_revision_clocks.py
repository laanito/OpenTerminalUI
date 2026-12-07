"""Add durable Note revision clocks; never rewrite Note content or financial data."""
from alembic import op
import sqlalchemy as sa

revision = "0029_note_revision_clocks"
down_revision = "0028_agent_mutation_receipts"
branch_labels = None
depends_on = None


def upgrade():
    if not sa.inspect(op.get_bind()).has_table("note_revisions"):
        op.create_table("note_revisions",
            sa.Column("note_id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("revision", sa.BigInteger(), nullable=False))
    if "ix_note_revisions_user_id" not in {i["name"] for i in sa.inspect(op.get_bind()).get_indexes("note_revisions")}:
        op.create_index("ix_note_revisions_user_id", "note_revisions", ["user_id"])
    # Idempotent backfill of revision metadata only; preserve existing clocks.
    if sa.inspect(op.get_bind()).has_table("notes"):
        op.execute(sa.text("INSERT INTO note_revisions (note_id, user_id, revision) "
            "SELECT n.id, n.user_id, 1 FROM notes n WHERE NOT EXISTS "
            "(SELECT 1 FROM note_revisions r WHERE r.note_id = n.id)"))


def downgrade():
    pass  # Preserve clocks/tombstones across binary rollback.
