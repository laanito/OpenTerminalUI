"""Frozen additive OAuth migration matches fresh ORM schema on both dialects."""
import importlib.util
import io
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

from backend.models.oauth import OAuthAccessToken, OAuthAuditEvent, OAuthClient, OAuthCode, OAuthGrant, OAuthRefreshToken, OAuthTokenFamily
from backend.shared.db import Base

MODELS = (OAuthClient, OAuthGrant, OAuthCode, OAuthTokenFamily, OAuthAccessToken, OAuthRefreshToken, OAuthAuditEvent)


def migration():
    path = Path(__file__).resolve().parents[1] / "alembic/versions/0025_oauth_storage.py"
    spec = importlib.util.spec_from_file_location("oauth_storage_migration_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_additive_migration_preserves_existing_data_and_matches_model_schema():
    module = migration()
    engine = sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("PRAGMA foreign_keys=ON")
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("INSERT INTO users VALUES ('retained-owner')")
        db.exec_driver_sql("CREATE TABLE retained_financial_data (id TEXT PRIMARY KEY, amount FLOAT)")
        db.exec_driver_sql("INSERT INTO retained_financial_data VALUES ('retained', 123.45)")
        module.op = Operations(MigrationContext.configure(db))
        module.upgrade()
        module.upgrade()
        module.downgrade()
        inspector = sa.inspect(db)
        for model in MODELS:
            table = model.__table__
            columns = {c["name"]: c for c in inspector.get_columns(table.name)}
            assert set(columns) == set(table.columns.keys())
            for col in table.columns:
                assert columns[col.name]["nullable"] == col.nullable
                assert str(columns[col.name]["type"]) == str(col.type.compile(dialect=engine.dialect))
            expected = {(tuple(fk.parent.name for fk in constraint.elements), tuple(fk.target_fullname for fk in constraint.elements)) for constraint in table.foreign_key_constraints}
            actual = {(tuple(fk["constrained_columns"]), tuple(f'{fk["referred_table"]}.{c}' for c in fk["referred_columns"])) for fk in inspector.get_foreign_keys(table.name)}
            assert actual == expected
            assert {i["name"] for i in inspector.get_indexes(table.name)} == {i.name for i in table.indexes}
            expected_unique = {tuple(c.name for c in constraint.columns) for constraint in table.constraints if isinstance(constraint, sa.UniqueConstraint)}
            assert {tuple(c["column_names"]) for c in inspector.get_unique_constraints(table.name)} == expected_unique
        assert db.exec_driver_sql("SELECT amount FROM retained_financial_data").scalar_one() == 123.45
        assert db.exec_driver_sql("SELECT id FROM users").scalar_one() == "retained-owner"
    engine.dispose()


def test_upgrade_accepts_fresh_create_all_database():
    module = migration()
    engine = sa.create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with engine.begin() as db:
        module.op = Operations(MigrationContext.configure(db))
        module.upgrade()
        assert sa.inspect(db).has_table("oauth_refresh_tokens")
    engine.dispose()


def test_postgres_ddl_is_additive_and_uses_portable_types(monkeypatch):
    module, output = migration(), io.StringIO()
    module.op = Operations(MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output}))
    class Inspector:
        def has_table(self, table): return False
        def get_indexes(self, table): return []
    monkeypatch.setattr(module.sa, "inspect", lambda _: Inspector())
    module.upgrade()
    module.downgrade()
    sql = output.getvalue()
    assert sql.count("CREATE TABLE oauth_") == 7
    assert "BIGINT" in sql and "JSON" in sql
    assert "FOREIGN KEY(grant_id, code_digest)" in sql
    assert "ON DELETE CASCADE" in sql
    assert all(word not in sql for word in ("ALTER ", "UPDATE ", "DELETE FROM", "DROP ", "AUTOINCREMENT"))
    assert len(module.revision) <= 32
    assert module.down_revision == "0024_mutual_fund_owners"
