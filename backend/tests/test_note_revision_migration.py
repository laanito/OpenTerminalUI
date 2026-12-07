"""Frozen additive clock migration preserves data and deletion history."""
import importlib.util
import io
from pathlib import Path
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from backend.models.note_revision import NoteRevisionORM
from backend.shared.db import Base


def migration():
    path = Path(__file__).resolve().parents[1] / "alembic/versions/0029_note_revision_clocks.py"
    spec = importlib.util.spec_from_file_location("note_revision_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_backfill_is_additive_repeat_safe_and_preserves_clocks_on_downgrade():
    module = migration()
    engine = sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("PRAGMA foreign_keys=ON")
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("CREATE TABLE notes (id VARCHAR(36) PRIMARY KEY, user_id VARCHAR(36), body TEXT)")
        db.exec_driver_sql("INSERT INTO users VALUES ('owner')")
        db.exec_driver_sql("INSERT INTO notes VALUES ('existing', 'owner', 'Unchanged evidence')")
        module.op = Operations(MigrationContext.configure(db))
        module.upgrade()
        assert db.exec_driver_sql("SELECT revision FROM note_revisions").scalar_one() == 1
        db.exec_driver_sql("UPDATE note_revisions SET revision=7")
        module.upgrade()
        assert db.exec_driver_sql("SELECT body FROM notes").scalar_one() == "Unchanged evidence"
        assert db.exec_driver_sql("SELECT revision FROM note_revisions").scalar_one() == 7
        db.exec_driver_sql("DELETE FROM notes")
        module.downgrade()
        assert db.exec_driver_sql("SELECT revision FROM note_revisions").scalar_one() == 7
        columns = {c["name"]:c for c in sa.inspect(db).get_columns("note_revisions")}
        for column in NoteRevisionORM.__table__.columns:
            assert str(columns[column.name]["type"]) == str(column.type.compile(dialect=engine.dialect))
            assert columns[column.name]["nullable"] == column.nullable
        db.exec_driver_sql("DELETE FROM users")
        assert db.exec_driver_sql("SELECT count(*) FROM note_revisions").scalar_one() == 0
    engine.dispose()


def test_clock_migration_accepts_startup_created_schema():
    engine = sa.create_engine("sqlite://")
    Base.metadata.create_all(engine)
    module = migration()
    with engine.begin() as db:
        module.op = Operations(MigrationContext.configure(db))
        module.upgrade()
        assert sa.inspect(db).has_table("note_revisions")
    engine.dispose()


def test_clock_postgres_ddl_uses_portable_types_and_owner_cascade(monkeypatch):
    module, output = migration(), io.StringIO()
    module.op = Operations(MigrationContext.configure(dialect_name="postgresql", opts={"as_sql":True,"output_buffer":output}))
    class Inspector:
        def has_table(self, table): return False
        def get_indexes(self, table): return []
    monkeypatch.setattr(module.sa, "inspect", lambda _: Inspector())
    module.upgrade()
    sql = output.getvalue()
    assert "CREATE TABLE note_revisions" in sql and "BIGINT" in sql
    assert "ON DELETE CASCADE" in sql and "FOREIGN KEY(note_id)" not in sql
    assert len(module.revision) <= 32 and module.down_revision == "0028_agent_mutation_receipts"
