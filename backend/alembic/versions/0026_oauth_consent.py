"""Persist single-use, browser-bound OAuth consent requests.

Revision ID: 0026_oauth_consent
Revises: 0025_oauth_storage
"""
from alembic import op
import sqlalchemy as sa

revision = "0026_oauth_consent"
down_revision = "0025_oauth_storage"
branch_labels = None
depends_on = None


def upgrade():
    if not sa.inspect(op.get_bind()).has_table("oauth_consent_requests"):
        op.create_table("oauth_consent_requests",
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("client_id", sa.String(128), sa.ForeignKey("oauth_clients.id", ondelete="CASCADE"), nullable=False),
            sa.Column("browser_digest", sa.String(64), nullable=False),
            sa.Column("owner_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
            sa.Column("csrf_digest", sa.String(64), nullable=True),
            sa.Column("issuer", sa.String(512), nullable=False),
            sa.Column("resource", sa.String(512), nullable=False),
            sa.Column("redirect_uri", sa.String(512), nullable=False),
            sa.Column("challenge", sa.String(43), nullable=False),
            sa.Column("state", sa.String(512), nullable=False),
            sa.Column("scopes", sa.JSON(), nullable=False),
            sa.Column("expires_at", sa.BigInteger(), nullable=False),
            sa.Column("consumed_at", sa.BigInteger(), nullable=True),
        )
    if "ix_oauth_consent_client_expiry" not in {i["name"] for i in sa.inspect(op.get_bind()).get_indexes("oauth_consent_requests")}:
        op.create_index("ix_oauth_consent_client_expiry", "oauth_consent_requests", ["client_id", "expires_at"])


def downgrade():
    # Preserve pending/consumed request evidence across a binary rollback.
    pass
