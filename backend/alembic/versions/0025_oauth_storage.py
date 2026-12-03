"""Add isolated OAuth storage; no credentials or financial records are migrated.

Revision ID: 0025_oauth_storage
Revises: 0024_mutual_fund_owners
"""
from alembic import op
import sqlalchemy as sa

revision = "0025_oauth_storage"
down_revision = "0024_mutual_fund_owners"
branch_labels = None
depends_on = None


def upgrade():
    # Explicit frozen definitions: never import live ORM models into migrations.
    tables = [
        ("oauth_clients", [
            sa.Column("id", sa.String(128), primary_key=True),
            sa.Column("name", sa.String(128), nullable=False),
            sa.Column("redirect_uris", sa.JSON(), nullable=False),
            sa.Column("scopes", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.BigInteger(), nullable=False),
            sa.Column("disabled_at", sa.BigInteger(), nullable=True),
        ]),
        ("oauth_grants", [
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("client_id", sa.String(128), sa.ForeignKey("oauth_clients.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(128), nullable=False),
            sa.Column("issuer", sa.String(512), nullable=False),
            sa.Column("resource", sa.String(512), nullable=False),
            sa.Column("scopes", sa.JSON(), nullable=False),
            sa.Column("portfolio_ids", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.BigInteger(), nullable=False),
            sa.Column("expires_at", sa.BigInteger(), nullable=False),
            sa.Column("revoked_at", sa.BigInteger(), nullable=True),
            sa.Column("revision", sa.Integer(), nullable=False),
        ]),
        ("oauth_codes", [
            sa.Column("digest", sa.String(64), primary_key=True),
            sa.Column("grant_id", sa.String(36), sa.ForeignKey("oauth_grants.id", ondelete="CASCADE"), nullable=False),
            sa.Column("redirect_uri", sa.String(512), nullable=False),
            sa.Column("challenge", sa.String(43), nullable=False),
            sa.UniqueConstraint("grant_id", "digest", name="uq_oauth_code_grant_digest"),
            sa.Column("created_at", sa.BigInteger(), nullable=False),
            sa.Column("expires_at", sa.BigInteger(), nullable=False),
            sa.Column("consumed_at", sa.BigInteger(), nullable=True),
        ]),
        ("oauth_token_families", [
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("grant_id", sa.String(36), sa.ForeignKey("oauth_grants.id", ondelete="CASCADE"), nullable=False),
            sa.Column("code_digest", sa.String(64), nullable=False, unique=True),
            sa.ForeignKeyConstraint(["grant_id", "code_digest"], ["oauth_codes.grant_id", "oauth_codes.digest"], ondelete="CASCADE", name="fk_oauth_family_grant_code"),
            sa.Column("created_at", sa.BigInteger(), nullable=False),
            sa.Column("expires_at", sa.BigInteger(), nullable=False),
            sa.Column("revoked_at", sa.BigInteger(), nullable=True),
        ]),
        ("oauth_access_tokens", [
            sa.Column("digest", sa.String(64), primary_key=True),
            sa.Column("family_id", sa.String(36), sa.ForeignKey("oauth_token_families.id", ondelete="CASCADE"), nullable=False),
            sa.Column("expires_at", sa.BigInteger(), nullable=False),
        ]),
        ("oauth_refresh_tokens", [
            sa.Column("digest", sa.String(64), primary_key=True),
            sa.Column("family_id", sa.String(36), sa.ForeignKey("oauth_token_families.id", ondelete="CASCADE"), nullable=False),
            sa.Column("expires_at", sa.BigInteger(), nullable=False),
            sa.Column("consumed_at", sa.BigInteger(), nullable=True),
        ]),
        ("oauth_audit_events", [
            sa.Column("id", sa.String(36), primary_key=True),
            sa.Column("grant_id", sa.String(36), sa.ForeignKey("oauth_grants.id", ondelete="CASCADE"), nullable=False),
            sa.Column("event", sa.String(32), nullable=False),
            sa.Column("occurred_at", sa.BigInteger(), nullable=False),
        ]),
    ]
    for table, columns in tables:
        if not sa.inspect(op.get_bind()).has_table(table):
            op.create_table(table, *columns)
    for name, table, columns in [
        ("ix_oauth_grants_owner", "oauth_grants", ["user_id", "created_at"]),
        ("ix_oauth_codes_grant_id", "oauth_codes", ["grant_id"]),
        ("ix_oauth_token_families_grant_id", "oauth_token_families", ["grant_id"]),
        ("ix_oauth_access_tokens_family_id", "oauth_access_tokens", ["family_id"]),
        ("ix_oauth_refresh_tokens_family_id", "oauth_refresh_tokens", ["family_id"]),
        ("ix_oauth_audit_grant_time", "oauth_audit_events", ["grant_id", "occurred_at"]),
    ]:
        if name not in {i["name"] for i in sa.inspect(op.get_bind()).get_indexes(table)}:
            op.create_index(name, table, columns)


def downgrade():
    # Preserve revocation/reuse evidence on binary rollback. Earlier binaries
    # have no OAuth endpoints and ignore these additive tables. No data loss.
    pass
