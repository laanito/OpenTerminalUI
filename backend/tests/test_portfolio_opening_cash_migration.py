"""Frozen additive evidence columns never invent or rewrite legacy cash history."""
import importlib.util
from io import StringIO
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    path=Path(__file__).resolve().parents[1]/"alembic/versions/0039_portfolio_opening_cash.py"
    spec=importlib.util.spec_from_file_location("opening_cash_migration",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assert module.down_revision=="0038_portfolio_base_currency" and len(module.revision)<=32
    return module


def test_upgrade_leaves_old_values_and_unknown_origins_unchanged_on_repeat_or_rollback():
    engine=sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT PRIMARY KEY, currency VARCHAR(8), starting_cash FLOAT, created_at TEXT, revision BIGINT)")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('funded','EUR',123.45,'2026-01-01',7),('zero','USD',0,'2026-01-02',3)")
        before=[tuple(r) for r in db.exec_driver_sql("SELECT * FROM portfolios ORDER BY id")]
        module=migration();module.op=Operations(MigrationContext.configure(db))
        module.upgrade();module.upgrade();module.downgrade()
        assert [tuple(r) for r in db.exec_driver_sql("SELECT * FROM portfolios ORDER BY id")]==[(*row,None,None,None) for row in before]
        columns={c["name"]:c for c in sa.inspect(db).get_columns("portfolios")}
        for key in ("opening_cash_recorded_amount","opening_cash_recorded_currency","opening_cash_recorded_at"):
            assert columns[key]["nullable"] and columns[key]["default"] is None
        assert isinstance(columns["opening_cash_recorded_amount"]["type"],sa.Float)
        assert columns["opening_cash_recorded_currency"]["type"].length==8
        assert isinstance(columns["opening_cash_recorded_at"]["type"],sa.DateTime)


def test_partial_or_existing_model_schema_preserves_captured_evidence():
    from backend.models import PortfolioORM, User
    from backend.shared.db import Base
    engine=sa.create_engine("sqlite://")
    Base.metadata.create_all(engine,tables=[User.__table__,PortfolioORM.__table__])
    with engine.begin() as db:
        db.exec_driver_sql("INSERT INTO portfolios (id,user_id,name,currency,starting_cash,created_at,revision,description,opening_cash_recorded_amount,opening_cash_recorded_currency,opening_cash_recorded_at) VALUES ('new','owner','Synthetic','GBP',0,'2026-01-01',2,'',0,'EUR','2026-01-01')")
        before=tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())
        module=migration();module.op=Operations(MigrationContext.configure(db))
        module.upgrade();module.downgrade();module.upgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())==before
    partial=sa.create_engine("sqlite://")
    with partial.begin() as db:
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT, starting_cash FLOAT, opening_cash_recorded_currency VARCHAR(8))")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('partial',12.5,'EUR')")
        module.op=Operations(MigrationContext.configure(db));module.upgrade();module.upgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())==('partial',12.5,'EUR',None,None)


def test_postgres_compiles_only_nullable_additions_without_defaults_or_backfill(monkeypatch):
    module=migration()
    class Inspector:
        def get_columns(self,table):
            assert table=="portfolios"
            return [{"name":"id"}]
    monkeypatch.setattr(module.sa,"inspect",lambda bind:Inspector())
    output=StringIO()
    module.op=Operations(MigrationContext.configure(dialect_name="postgresql",opts={"as_sql":True,"output_buffer":output}))
    module.upgrade();module.downgrade();sql=output.getvalue()
    assert sql.count("ALTER TABLE portfolios ADD COLUMN")==3
    assert "opening_cash_recorded_amount FLOAT" in sql and "opening_cash_recorded_currency VARCHAR(8)" in sql
    assert "opening_cash_recorded_at TIMESTAMP WITHOUT TIME ZONE" in sql
    assert not any(word in sql.upper() for word in ("UPDATE ","INSERT ","DELETE ","DROP "," DEFAULT ","NOT NULL"))
