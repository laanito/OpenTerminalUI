"""Frozen additive Journal metadata migration preserves original research values."""
import importlib.util
import io
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from backend.models.journal import JournalEntry


def migration():
    path=Path(__file__).resolve().parents[1]/"alembic/versions/0030_journal_domain.py"
    spec=importlib.util.spec_from_file_location("journal_domain_migration",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def test_legacy_migration_preserves_values_unknown_currency_identity_and_revisions():
    engine=sa.create_engine("sqlite://")
    module=migration()
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE journal_entries (id INTEGER PRIMARY KEY, user_id VARCHAR(36), quantity FLOAT, fees FLOAT, notes TEXT, updated_at TEXT)")
        db.exec_driver_sql("CREATE INDEX ix_journal_entries_user_id ON journal_entries(user_id)")
        db.exec_driver_sql("INSERT INTO journal_entries VALUES (1,'owner',0.00000001,0.000001,'Original synthetic rationale','2026-01-01')")
        module.op=Operations(MigrationContext.configure(db))
        module.upgrade()
        original=tuple(db.exec_driver_sql("SELECT quantity,fees,notes,updated_at FROM journal_entries").one())
        assert original==(1e-8,1e-6,"Original synthetic rationale","2026-01-01")
        resource=str(uuid5(NAMESPACE_URL,"openterminalui:journal:owner:1"))
        assert tuple(db.exec_driver_sql("SELECT resource_id, revision, monetary_currency FROM journal_entries").one())==(resource,1,None)
        db.exec_driver_sql("UPDATE journal_entries SET revision=7, monetary_currency='GBp'")
        module.upgrade();module.downgrade()
        assert tuple(db.exec_driver_sql("SELECT resource_id, revision, monetary_currency FROM journal_entries").one())==(resource,7,"GBp")
        assert tuple(db.exec_driver_sql("SELECT quantity,fees,notes,updated_at FROM journal_entries").one())==original
        indexes={i["name"]:i for i in sa.inspect(db).get_indexes("journal_entries")}
        assert indexes["ix_journal_entries_resource_id"]["unique"] and "ix_journal_entries_user_id" in indexes
    engine.dispose()


def test_upgrade_accepts_fresh_orm_schema():
    engine=sa.create_engine("sqlite://")
    JournalEntry.__table__.create(engine)
    module=migration()
    with engine.begin() as db:
        module.op=Operations(MigrationContext.configure(db))
        module.upgrade()
        cols={c["name"]:c for c in sa.inspect(db).get_columns("journal_entries")}
        for column in JournalEntry.__table__.columns:
            assert str(cols[column.name]["type"])==str(column.type.compile(dialect=engine.dialect))
            assert cols[column.name]["nullable"]==column.nullable
    engine.dispose()


def test_postgres_ddl_adds_metadata_without_rebuilding_or_changing_trade_values(monkeypatch):
    module,output=migration(),io.StringIO()
    module.op=Operations(MigrationContext.configure(dialect_name="postgresql",opts={"as_sql":True,"output_buffer":output}))
    class Bind:
        def execute(self,*args,**kwargs):
            class Result:
                def fetchall(self):return []
            return Result()
    class Inspector:
        def get_columns(self,table):return [{"name":"id"},{"name":"user_id"}]
        def get_indexes(self,table):return []
    monkeypatch.setattr(module.op,"get_bind",lambda:Bind())
    monkeypatch.setattr(module.sa,"inspect",lambda _:Inspector())
    module.upgrade()
    ddl=output.getvalue()
    assert "ADD COLUMN revision BIGINT DEFAULT 1 NOT NULL" in ddl
    assert "ADD COLUMN monetary_currency VARCHAR(16)" in ddl
    assert "CREATE UNIQUE INDEX ix_journal_entries_resource_id" in ddl
    assert all(word not in ddl for word in ("DROP ","RENAME ","UPDATE ","TYPE FLOAT","DELETE "))
    assert module.down_revision=="0029_note_revision_clocks" and len(module.revision)<=32
