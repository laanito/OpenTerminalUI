"""Add nullable ownership without assigning or rewriting legacy fund holdings.

Revision ID: 0024_mutual_fund_owners
Revises: 0023_journal_fractional_quantity
"""
from alembic import op
import sqlalchemy as sa

revision = "0024_mutual_fund_owners"
down_revision = "0023_journal_fractional_quantity"
branch_labels = None
depends_on = None
TABLE = "portfolio_mutual_funds"


def upgrade():
    bind = op.get_bind()
    columns = {column["name"] for column in sa.inspect(bind).get_columns(TABLE)}
    if "user_id" not in columns:
        if bind.dialect.name == "sqlite":
            # SQLite supports nullable REFERENCES additions without a table copy.
            op.execute("ALTER TABLE portfolio_mutual_funds ADD COLUMN user_id VARCHAR(36) REFERENCES users(id) ON DELETE CASCADE")
        else:
            op.add_column(TABLE, sa.Column("user_id", sa.String(36), nullable=True))
    foreign_keys = sa.inspect(bind).get_foreign_keys(TABLE)
    owned_fk = any(fk["constrained_columns"] == ["user_id"] and fk["referred_table"] == "users" and fk["referred_columns"] == ["id"] for fk in foreign_keys)
    if not owned_fk:
        if bind.dialect.name == "sqlite":
            raise RuntimeError("Existing mutual-fund user_id lacks its owner foreign key; review the schema instead of rebuilding legacy data automatically")
        op.create_foreign_key("fk_mutual_funds_owner", TABLE, "users", ["user_id"], ["id"], ondelete="CASCADE")
    if not any(index["column_names"] == ["user_id"] for index in sa.inspect(bind).get_indexes(TABLE)):
        op.create_index("ix_portfolio_mutual_funds_user_id", TABLE, ["user_id"])


def downgrade():
    # Keep ownership and data. An old binary would re-expose private rows;
    # application rollback to a version without owner filtering is unsafe.
    pass
