"""Frozen additive batch/row metadata schema, never a rewrite of trade evidence."""
import importlib.util
import io
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

from backend.models.journal_import import JournalImportBatch, JournalImportRow
from backend.shared.db import Base


def migration():
    path=Path(__file__).resolve().parents[1]/"alembic/versions/0032_journal_import.py"
    spec=importlib.util.spec_from_file_location("journal_import_migration",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def test_additive_schema_preserves_original_data_and_outcomes_after_repeat_or_downgrade():
    engine=sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("PRAGMA foreign_keys=ON")
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("INSERT INTO users VALUES ('synthetic-owner')")
        db.exec_driver_sql("CREATE TABLE retained_evidence (hash TEXT, amount FLOAT)")
        db.exec_driver_sql("INSERT INTO retained_evidence VALUES ('original',123.45)")
        module=migration();module.op=Operations(MigrationContext.configure(db))
        module.upgrade();module.upgrade()
        for model in [JournalImportBatch,JournalImportRow]:
            actual={c["name"]:c for c in sa.inspect(db).get_columns(model.__tablename__)}
            assert set(actual)==set(model.__table__.columns.keys())
            for col in model.__table__.columns:
                assert actual[col.name]["nullable"]==col.nullable
                assert str(actual[col.name]["type"])==str(col.type.compile(dialect=engine.dialect))
        assert {fk["referred_table"] for fk in sa.inspect(db).get_foreign_keys("journal_import_rows")}=={"journal_import_batches"}
        db.exec_driver_sql("INSERT INTO journal_import_batches VALUES ('batch','synthetic-owner',1)")
        db.exec_driver_sql("INSERT INTO journal_import_rows VALUES ('batch','stable-row','resource',42,1)")
        module.downgrade();module.upgrade()
        assert db.exec_driver_sql("SELECT record_id,resource_revision FROM journal_import_rows").one()==(42,1)
        assert db.exec_driver_sql("SELECT hash,amount FROM retained_evidence").one()==('original',123.45)
        db.exec_driver_sql("DELETE FROM users WHERE id='synthetic-owner'")
        assert db.exec_driver_sql("SELECT count(*) FROM journal_import_rows").scalar_one()==0
    engine.dispose()


def test_create_all_then_upgrade_and_postgres_ddl_are_additive(monkeypatch):
    engine=sa.create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with engine.begin() as db:
        module=migration();module.op=Operations(MigrationContext.configure(db));module.upgrade()
    engine.dispose()
    module=migration();output=io.StringIO()
    module.op=Operations(MigrationContext.configure(dialect_name="postgresql",opts={"as_sql":True,"output_buffer":output}))
    class Inspector:
        def get_table_names(self):return []
    monkeypatch.setattr(module.sa,"inspect",lambda _:Inspector())
    module.upgrade();module.downgrade();sql=output.getvalue()
    assert sql.count("CREATE TABLE")==2 and "BIGINT" in sql and "ON DELETE CASCADE" in sql
    assert all(word not in sql for word in ["ALTER ","DROP ","UPDATE ","INSERT ","DELETE FROM","REFERENCES journal_entries"])
    assert len(module.revision)<=32 and module.down_revision=="0031_agent_record_reference"
