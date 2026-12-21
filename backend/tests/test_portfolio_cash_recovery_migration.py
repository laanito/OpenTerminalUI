"""Frozen additive recovery storage, no legacy evidence/financial backfill."""
import importlib.util
from io import StringIO
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    path=Path(__file__).resolve().parents[1]/"alembic/versions/0040_opening_cash_recovery.py"
    spec=importlib.util.spec_from_file_location("cash_recovery_migration",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assert module.down_revision=="0039_portfolio_opening_cash" and len(module.revision)<=32
    return module


def test_additive_repeat_partial_upgrade_and_downgrade_preserve_sources_and_audit():
    from backend.models import PortfolioCashRecovery
    engine=sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("INSERT INTO users VALUES ('owner')")
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT PRIMARY KEY, currency VARCHAR(8), starting_cash FLOAT, created_at TEXT, revision BIGINT)")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('legacy','USD',123.45,'2026-01-01',7)")
        before=tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())
        module=migration();module.op=Operations(MigrationContext.configure(db));module.upgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())==(*before,None)
        assert db.exec_driver_sql("SELECT COUNT(*) FROM portfolio_cash_recoveries").scalar()==0
        db.exec_driver_sql("INSERT INTO portfolio_cash_recoveries VALUES ('original','owner','legacy','synthetic','hash','actor','updated',NULL,0,1,123.45,'EUR','2026-01-01','statement','reason','2026-12-01')")
        db.exec_driver_sql("UPDATE portfolios SET opening_cash_recovery_id='original'")
        saved=tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())
        audit=tuple(db.exec_driver_sql("SELECT * FROM portfolio_cash_recoveries").one())
        module.upgrade();module.downgrade();module.upgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())==saved
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolio_cash_recoveries").one())==audit
        db.exec_driver_sql("DELETE FROM portfolios")
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolio_cash_recoveries").one())==audit
        inspector=sa.inspect(db)
        assert [fk["referred_table"] for fk in inspector.get_foreign_keys("portfolio_cash_recoveries")]==["users"]
        actual={c["name"]:(getattr(c["type"],"length",None),c["nullable"]) for c in inspector.get_columns("portfolio_cash_recoveries")}
        expected={c.name:(getattr(c.type,"length",None),c.nullable) for c in PortfolioCashRecovery.__table__.columns}
        assert actual==expected
        # A partial upgrade with the table retained but pointer missing is safe.
        db.exec_driver_sql("ALTER TABLE portfolios DROP COLUMN opening_cash_recovery_id")
        module.upgrade();module.upgrade()
        pointer=next(c for c in sa.inspect(db).get_columns("portfolios") if c["name"]=="opening_cash_recovery_id")
        assert pointer["nullable"] and pointer["default"] is None
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolio_cash_recoveries").one())==audit


def test_postgres_ddl_has_no_financial_backfill_or_account_fk(monkeypatch):
    module=migration()
    class Inspector:
        def get_columns(self,table):return [{"name":"id"}]
        def get_table_names(self):return ["users","portfolios"]
    monkeypatch.setattr(module.sa,"inspect",lambda bind:Inspector())
    output=StringIO()
    module.op=Operations(MigrationContext.configure(dialect_name="postgresql",opts={"as_sql":True,"output_buffer":output}))
    module.upgrade();module.downgrade();sql=output.getvalue()
    assert "CREATE TABLE portfolio_cash_recoveries" in sql and "ADD COLUMN opening_cash_recovery_id VARCHAR(36)" in sql
    assert "REFERENCES users" in sql and "REFERENCES portfolios" not in sql
    assert "UNIQUE (user_id, operation_id)" in sql
    assert not any(word in sql.upper() for word in ("UPDATE ","INSERT ","DELETE FROM", "DROP "," DEFAULT "))
