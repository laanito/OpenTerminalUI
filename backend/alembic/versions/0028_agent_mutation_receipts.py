"""Add owner-bound mutation receipts and metadata audit without domain backfill.

Revision ID: 0028_agent_mutation_receipts
Revises: 0027_brain_chunks
"""
from alembic import op
import sqlalchemy as sa

revision = "0028_agent_mutation_receipts"
down_revision = "0027_brain_chunks"
branch_labels = None
depends_on = None


def upgrade():
    if not sa.inspect(op.get_bind()).has_table("agent_mutation_receipts"):
        op.create_table("agent_mutation_receipts",
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("operation_id", sa.String(64), primary_key=True),
            sa.Column("tool", sa.String(64), nullable=False),
            sa.Column("target_id", sa.String(36), nullable=False),
            sa.Column("request_hash", sa.String(64), nullable=False),
            sa.Column("result_code", sa.String(16), nullable=False),
            sa.Column("resource_revision", sa.BigInteger(), nullable=False),
            sa.Column("actor_client_id", sa.String(128), nullable=False),
            sa.Column("actor_grant_id", sa.String(36), nullable=False),
            sa.Column("committed_at", sa.BigInteger(), nullable=False),
        )
    if not sa.inspect(op.get_bind()).has_table("agent_mutation_events"):
        op.create_table("agent_mutation_events",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("operation_id", sa.String(64), nullable=False),
            sa.Column("tool", sa.String(64), nullable=False),
            sa.Column("kind", sa.String(16), nullable=False),
            sa.Column("actor_client_id", sa.String(128), nullable=False),
            sa.Column("actor_grant_id", sa.String(36), nullable=False),
            sa.Column("created_at", sa.BigInteger(), nullable=False),
        )
    if "ix_agent_mutation_events_owner_operation" not in {i["name"] for i in sa.inspect(op.get_bind()).get_indexes("agent_mutation_events")}:
        op.create_index("ix_agent_mutation_events_owner_operation", "agent_mutation_events", ["user_id", "operation_id", "created_at"])


def downgrade():
    # Preserve committed operation/retry evidence across binary rollback.
    pass
