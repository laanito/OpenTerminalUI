"""Frozen additive reconciliation evidence on SQLite and PostgreSQL DDL."""
import importlib.util
from io import StringIO
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    path = Path(__file__).resolve().parents[1] / "alembic/versions/0045_portfolio_reconciliation.py"
    spec = importlib.util.spec_from_file_location("reconciliation_migration", path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    assert module.down_revision == "0044_portfolio_recorded_order" and len(module.revision) <= 32
    return module


def test_repeat_upgrade_downgrade_source_deletion_and_owner_retention():
    from backend.models import PortfolioReconciliation as Manifest
    engine = sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("PRAGMA foreign_keys=ON")
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("INSERT INTO users VALUES ('owner')")
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT PRIMARY KEY, currency VARCHAR(8), starting_cash FLOAT)")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('legacy','EUR',123.45)")
        db.exec_driver_sql("CREATE TABLE portfolio_transactions (id TEXT PRIMARY KEY, portfolio_id TEXT, price FLOAT)")
        db.exec_driver_sql("INSERT INTO portfolio_transactions VALUES ('operation','legacy',12.34)")
        before = [db.exec_driver_sql(f"SELECT * FROM {name}").all() for name in ("portfolios", "portfolio_transactions")]
        module = migration(); module.op = Operations(MigrationContext.configure(db)); module.upgrade()
        assert db.exec_driver_sql("SELECT COUNT(*) FROM portfolio_reconciliations").scalar() == 0
        db.execute(Manifest.__table__.insert().values(id="outcome", user_id="owner", portfolio_id="legacy",
            operation_id="synthetic", request_hash="0" * 64, actor_client_id="client", actor_grant_id="grant",
            version=1, recorded_at=1800000000, content_hash="1" * 64, payload_json="{}"))
        outcome = db.exec_driver_sql("SELECT * FROM portfolio_reconciliations").all()
        module.upgrade(); module.downgrade(); module.upgrade()
        assert [db.exec_driver_sql(f"SELECT * FROM {name}").all() for name in ("portfolios", "portfolio_transactions")] == before
        assert db.exec_driver_sql("SELECT * FROM portfolio_reconciliations").all() == outcome
        db.exec_driver_sql("DELETE FROM portfolio_transactions"); db.exec_driver_sql("DELETE FROM portfolios")
        assert db.exec_driver_sql("SELECT * FROM portfolio_reconciliations").all() == outcome
        inspector = sa.inspect(db)
        assert [fk["referred_table"] for fk in inspector.get_foreign_keys(Manifest.__tablename__)] == ["users"]
        actual = {c["name"]: (getattr(c["type"], "length", None), c["nullable"]) for c in inspector.get_columns(Manifest.__tablename__)}
        expected = {c.name: (getattr(c.type, "length", None), c.nullable) for c in Manifest.__table__.columns}
        assert actual == expected
        constraints = inspector.get_unique_constraints(Manifest.__tablename__)
        assert any(c["column_names"] == ["user_id", "operation_id"] for c in constraints)
        db.exec_driver_sql("DELETE FROM users")
        assert db.exec_driver_sql("SELECT COUNT(*) FROM portfolio_reconciliations").scalar() == 0


def test_postgres_ddl_is_metadata_only_and_retains_source_independent_audit(monkeypatch):
    module = migration()
    class Inspector:
        def get_table_names(self): return ["users", "portfolios", "portfolio_transactions"]
    monkeypatch.setattr(module.sa, "inspect", lambda bind: Inspector())
    output = StringIO()
    module.op = Operations(MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output}))
    module.upgrade(); module.downgrade(); sql = output.getvalue()
    assert "CREATE TABLE portfolio_reconciliations" in sql and "REFERENCES users" in sql
    assert "REFERENCES portfolios" not in sql and "REFERENCES portfolio_transactions" not in sql
    assert not any(token in sql.upper() for token in ("UPDATE ", "INSERT ", "DELETE FROM", "ALTER TABLE", "DROP ", " DEFAULT "))
