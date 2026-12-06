"""Migrate the portable Brain index previously created only at app startup.

Revision ID: 0027_brain_chunks
Revises: 0026_oauth_consent

Existing tables, private chunks and optional pgvector columns are preserved.
No embedding model, source indexing or native-vector setup runs in this migration.
"""
from alembic import op
import sqlalchemy as sa

revision = "0027_brain_chunks"
down_revision = "0026_oauth_consent"
branch_labels = None
depends_on = None


def upgrade():
    if not sa.inspect(op.get_bind()).has_table("brain_chunks"):
        # Frozen portable schema, independent of live ORM or optional pgvector DDL.
        op.create_table("brain_chunks",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("source", sa.String(32), nullable=False),
            sa.Column("ref_id", sa.String(64), nullable=False),
            sa.Column("symbol", sa.String(64), nullable=True),
            sa.Column("title", sa.String(256), nullable=False),
            sa.Column("chunk_text", sa.Text(), nullable=False),
            sa.Column("meta_json", sa.JSON(), nullable=False),
            sa.Column("content_hash", sa.String(64), nullable=False),
            sa.Column("dim", sa.Integer(), nullable=False),
            sa.Column("vector_json", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.UniqueConstraint("user_id", "source", "ref_id", name="uq_brain_chunk_user_source_ref"),
        )
    existing = {index["name"] for index in sa.inspect(op.get_bind()).get_indexes("brain_chunks")}
    for column in ("user_id", "source", "ref_id", "symbol", "content_hash"):
        name = f"ix_brain_chunks_{column}"
        if name not in existing:
            op.create_index(name, "brain_chunks", [column])


def downgrade():
    # Preserve private research/index data on binary rollback; upgrade is repeatable.
    pass
