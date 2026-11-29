import importlib.util
import io
from pathlib import Path
import pytest
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    path = Path(__file__).resolve().parents[1] / "alembic/versions/0024_mutual_fund_owners.py"
    spec = importlib.util.spec_from_file_location("mutual_fund_owner_migration_test", path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def test_sqlite_additive_owner_preserves_rows_and_enforces_references():
    module = migration(); engine = sa.create_engine("sqlite:///:memory:")
    with engine.connect() as db:
        db.exec_driver_sql("PRAGMA foreign_keys=ON")
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("CREATE TABLE portfolio_mutual_funds (id TEXT PRIMARY KEY, units FLOAT, avg_nav FLOAT, sip_transactions TEXT)")
        db.exec_driver_sql("CREATE INDEX retained_units_index ON portfolio_mutual_funds(units)")
        db.exec_driver_sql("INSERT INTO portfolio_mutual_funds VALUES ('legacy', 1.125, 100.25, '[1,2]')")
        db.commit()
        module.op = Operations(MigrationContext.configure(db))
        module.upgrade(); module.upgrade()
        assert tuple(db.exec_driver_sql("SELECT id, units, avg_nav, sip_transactions, user_id FROM portfolio_mutual_funds").one()) == ("legacy", 1.125, 100.25, "[1,2]", None)
        assert any(i["name"] == "retained_units_index" for i in sa.inspect(db).get_indexes("portfolio_mutual_funds"))
        db.exec_driver_sql("INSERT INTO users VALUES ('alice')")
        db.exec_driver_sql("INSERT INTO portfolio_mutual_funds VALUES ('owned', 0.00000001, 100.25, '[]', 'alice')")
        with pytest.raises(sa.exc.IntegrityError):
            db.exec_driver_sql("INSERT INTO portfolio_mutual_funds VALUES ('invalid', 1, 1, '[]', 'missing')")
        module.downgrade(); module.upgrade()
        assert db.exec_driver_sql("SELECT user_id FROM portfolio_mutual_funds WHERE id='owned'").scalar_one() == "alice"
        db.exec_driver_sql("DELETE FROM users WHERE id='alice'")
        assert db.exec_driver_sql("SELECT id FROM portfolio_mutual_funds").scalars().all() == ["legacy"]
    engine.dispose()


def test_metadata_created_database_is_already_compatible():
    from backend.models import PortfolioMutualFundHolding
    from backend.shared.db import Base
    module = migration(); engine = sa.create_engine("sqlite:///:memory:"); Base.metadata.create_all(engine)
    with engine.begin() as db:
        module.op = Operations(MigrationContext.configure(db)); module.upgrade(); module.upgrade()
        column = next(c for c in sa.inspect(db).get_columns("portfolio_mutual_funds") if c["name"] == "user_id")
        assert column["nullable"] is True and column["default"] is None
    engine.dispose()


def test_sqlite_existing_ownership_column_without_fk_requires_review():
    module = migration(); engine = sa.create_engine("sqlite:///:memory:")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE portfolio_mutual_funds (id TEXT PRIMARY KEY, user_id TEXT)")
        db.exec_driver_sql("INSERT INTO portfolio_mutual_funds VALUES ('old', 'owner')")
        module.op = Operations(MigrationContext.configure(db))
        with pytest.raises(RuntimeError, match="review the schema"):
            module.upgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolio_mutual_funds").one()) == ("old", "owner")
    engine.dispose()


def test_postgres_ddl_is_nullable_addition_without_backfill_or_table_rebuild(monkeypatch):
    module = migration(); output = io.StringIO()
    module.op = Operations(MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output}))
    class Inspector:
        def get_columns(self, table): return [{"name": "id"}]
        def get_foreign_keys(self, table): return []
        def get_indexes(self, table): return []
    monkeypatch.setattr(module.sa, "inspect", lambda _: Inspector())
    module.upgrade(); module.downgrade(); sql = output.getvalue()
    assert "ADD COLUMN user_id VARCHAR(36)" in sql and "REFERENCES users (id) ON DELETE CASCADE" in sql
    assert "CREATE INDEX ix_portfolio_mutual_funds_user_id" in sql
    assert all(word not in sql for word in ["NOT NULL", "DEFAULT", "UPDATE ", "DELETE FROM", "DROP ", "RENAME "])
    assert len(module.revision) <= 32 and module.down_revision == "0023_journal_fractional_quantity"
