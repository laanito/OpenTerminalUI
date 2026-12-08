"""Account revision upgrade changes metadata only, including existing databases."""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    path = Path(__file__).resolve().parents[1] / "alembic/versions/0033_portfolio_account_revision.py"
    spec = importlib.util.spec_from_file_location("portfolio_account_revision", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_existing_values_unchanged_on_repeat_upgrade_and_binary_rollback():
    engine = sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT PRIMARY KEY, name TEXT, description TEXT, currency TEXT, starting_cash FLOAT, created_at TEXT)")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('synthetic', 'Core', 'Original thesis', 'EUR', 123.45, '2026-01-01')")
        before = tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())
        module = migration()
        module.op = Operations(MigrationContext.configure(db))
        module.upgrade()
        module.upgrade()
        module.downgrade()
        row = tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())
        assert row == (*before, 1)
        column = next(c for c in sa.inspect(db).get_columns("portfolios") if c["name"] == "revision")
        assert not column["nullable"] and isinstance(column["type"], sa.BigInteger)


def test_model_created_schema_can_upgrade_without_duplicate_column():
    from backend.models import PortfolioORM, User
    from backend.shared.db import Base
    engine = sa.create_engine("sqlite://")
    Base.metadata.create_all(engine, tables=[User.__table__, PortfolioORM.__table__])
    with engine.begin() as db:
        module = migration()
        module.op = Operations(MigrationContext.configure(db))
        module.upgrade()
        assert len([c for c in sa.inspect(db).get_columns("portfolios") if c["name"] == "revision"]) == 1


def test_postgres_upgrade_is_one_additive_bigint_default_column(monkeypatch):
    module = migration()
    class Inspector:
        def get_columns(self, table):
            assert table == "portfolios"
            return [{"name": "id"}]
    monkeypatch.setattr(module.sa, "inspect", lambda bind: Inspector())
    from io import StringIO
    output = StringIO()
    module.op = Operations(MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output}))
    module.upgrade()
    assert output.getvalue().strip() == "ALTER TABLE portfolios ADD COLUMN revision BIGINT DEFAULT 1 NOT NULL;"
