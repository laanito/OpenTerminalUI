"""Add Journal resource identity, revision and recorded monetary unit metadata."""
from uuid import NAMESPACE_URL, uuid5
from alembic import op
import sqlalchemy as sa

revision = "0030_journal_domain"
down_revision = "0029_note_revision_clocks"
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    columns = {c["name"] for c in sa.inspect(bind).get_columns("journal_entries")}
    if "resource_id" not in columns:
        op.add_column("journal_entries", sa.Column("resource_id", sa.String(36), nullable=True))
    if "revision" not in columns:
        op.add_column("journal_entries", sa.Column("revision", sa.BigInteger(), nullable=False, server_default=sa.text("1")))
    if "monetary_currency" not in columns:
        op.add_column("journal_entries", sa.Column("monetary_currency", sa.String(16), nullable=True))
    # Backfill identity metadata only in bounded batches. Never infer denomination
    # or change trade values, PnL, dates, fees, narrative or existing resource IDs.
    last_id = -1
    while True:
        rows = bind.execute(sa.text("SELECT id, user_id FROM journal_entries WHERE resource_id IS NULL AND id > :last ORDER BY id LIMIT 500"), {"last": last_id}).fetchall()
        if not rows:
            break
        for row in rows:
            identity = str(uuid5(NAMESPACE_URL, f"openterminalui:journal:{row.user_id}:{row.id}"))
            bind.execute(sa.text("UPDATE journal_entries SET resource_id=:resource WHERE id=:id AND resource_id IS NULL"), {"resource": identity, "id": row.id})
        last_id = rows[-1].id
    if "ix_journal_entries_resource_id" not in {i["name"] for i in sa.inspect(bind).get_indexes("journal_entries")}:
        op.create_index("ix_journal_entries_resource_id", "journal_entries", ["resource_id"], unique=True)


def downgrade():
    pass  # Preserve domain identity/version/denomination evidence on rollback.
