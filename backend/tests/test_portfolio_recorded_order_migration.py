from importlib import import_module
from io import StringIO

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

migration = import_module("backend.alembic.versions.0044_portfolio_recorded_order")


def test_nullable_and_repeatable_without_enrollment(monkeypatch):
    assert migration.down_revision == "0043_portfolio_corrections"
    tables = ("portfolios", "portfolio_holdings", "portfolio_transactions")
    with sa.create_engine("sqlite://").begin() as db:
        for table in tables:
            db.exec_driver_sql(f"CREATE TABLE {table} (id TEXT PRIMARY KEY)")
            db.exec_driver_sql(f"INSERT INTO {table} VALUES ('legacy')")
        monkeypatch.setattr(migration, "op", Operations(MigrationContext.configure(db)))
        migration.upgrade()
        migration.upgrade()
        for table in tables:
            assert db.exec_driver_sql(f"SELECT * FROM {table}").one() == (
                ("legacy", None) if table == "portfolios" else ("legacy", None, None))
        db.exec_driver_sql("UPDATE portfolio_transactions SET original_id='earlier'")
        migration.downgrade()
        migration.upgrade()
        assert db.exec_driver_sql("SELECT original_id FROM portfolio_transactions").scalar_one() == "earlier"


def test_postgres_additive_ddl(monkeypatch):
    output = StringIO()
    context = MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output})
    monkeypatch.setattr(migration, "op", Operations(context))

    class Inspector:
        def get_columns(self, table):
            return [{"name": "id"}]

    monkeypatch.setattr(migration.sa, "inspect", lambda bind: Inspector())
    migration.upgrade()
    sql = output.getvalue()
    assert sql.count("ADD COLUMN") == 5
    assert "UPDATE" not in sql and "DEFAULT" not in sql and "NOT NULL" not in sql
