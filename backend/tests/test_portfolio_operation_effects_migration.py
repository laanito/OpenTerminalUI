"""Frozen additive effect evidence; no financial backfill or source cascade."""
import importlib.util
from datetime import datetime
from io import StringIO
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    path=Path(__file__).resolve().parents[1]/"alembic/versions/0042_portfolio_op_effects.py"
    spec=importlib.util.spec_from_file_location("operation_effect_migration",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assert module.down_revision=="0041_portfolio_funded_base" and len(module.revision)<=32
    return module


def test_repeat_upgrade_and_binary_downgrade_retain_evidence_and_native_rows():
    from backend.models import PortfolioOperationEffect as Effect
    engine=sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("INSERT INTO users VALUES ('owner')")
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT PRIMARY KEY, currency VARCHAR(8), starting_cash FLOAT)")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('legacy','EUR',123.45)")
        db.exec_driver_sql("CREATE TABLE portfolio_transactions (id TEXT PRIMARY KEY, portfolio_id TEXT, price FLOAT)")
        db.exec_driver_sql("INSERT INTO portfolio_transactions VALUES ('operation','legacy',12.34)")
        before=[db.exec_driver_sql(f"SELECT * FROM {name}").all() for name in ("portfolios","portfolio_transactions")]
        module=migration();module.op=Operations(MigrationContext.configure(db));module.upgrade()
        assert db.exec_driver_sql("SELECT COUNT(*) FROM portfolio_operation_effects").scalar()==0
        db.execute(Effect.__table__.insert().values(transaction_id="operation",user_id="owner",portfolio_id="legacy",version=1,
            status="source_exceeds_bounds",before_fingerprint=None,after_fingerprint=None,payload_json=None,recorded_at=datetime(2026,1,1)))
        evidence=db.exec_driver_sql("SELECT * FROM portfolio_operation_effects").all()
        module.upgrade();module.downgrade();module.upgrade()
        assert [db.exec_driver_sql(f"SELECT * FROM {name}").all() for name in ("portfolios","portfolio_transactions")]==before
        assert db.exec_driver_sql("SELECT * FROM portfolio_operation_effects").all()==evidence
        db.exec_driver_sql("DELETE FROM portfolio_transactions");db.exec_driver_sql("DELETE FROM portfolios")
        assert db.exec_driver_sql("SELECT * FROM portfolio_operation_effects").all()==evidence
        inspector=sa.inspect(db)
        assert [fk["referred_table"] for fk in inspector.get_foreign_keys(Effect.__tablename__)]==["users"]
        actual={c["name"]:(getattr(c["type"],"length",None),c["nullable"]) for c in inspector.get_columns(Effect.__tablename__)}
        expected={c.name:(getattr(c.type,"length",None),c.nullable) for c in Effect.__table__.columns}
        assert actual==expected


def test_postgres_ddl_adds_only_retained_metadata(monkeypatch):
    module=migration()
    class Inspector:
        def get_table_names(self):return ["users","portfolios","portfolio_transactions"]
    monkeypatch.setattr(module.sa,"inspect",lambda bind:Inspector())
    output=StringIO()
    module.op=Operations(MigrationContext.configure(dialect_name="postgresql",opts={"as_sql":True,"output_buffer":output}))
    module.upgrade();module.downgrade();sql=output.getvalue()
    assert "CREATE TABLE portfolio_operation_effects" in sql and "REFERENCES users" in sql
    assert "REFERENCES portfolios" not in sql and "REFERENCES portfolio_transactions" not in sql
    assert not any(token in sql.upper() for token in ("UPDATE ","INSERT ","DELETE FROM","ALTER TABLE","DROP "," DEFAULT "))
