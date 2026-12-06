"""Migration-only install and adoption preserve existing private index rows."""
import importlib.util
from datetime import datetime
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy.orm import Session

from backend.models.brain import BrainChunkORM
from backend.models.user import User
from backend.shared.db import Base


def migration(connection):
    path = Path(__file__).resolve().parents[1] / "alembic/versions/0027_brain_chunks.py"
    spec = importlib.util.spec_from_file_location("brain_chunks_migration", path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    module.op = Operations(MigrationContext.configure(connection))
    return module


def seed(connection):
    with Session(bind=connection, join_transaction_mode="create_savepoint") as db:
        db.add(User(id="owner", email="owner@example.test", hashed_password="unused")); db.flush()
        db.add(BrainChunkORM(id="existing", user_id="owner", source="note", ref_id="stable-ref",
            title="Private synthetic evidence", chunk_text="Preserve this", meta_json={"source_ref_id": "note-id"},
            content_hash="a"*64, dim=2, vector_json=[1., 0.], created_at=datetime(2026, 1, 1), updated_at=datetime(2026, 1, 1)))
        db.commit()


def test_fresh_migration_creates_portable_table_without_application_startup():
    engine = sa.create_engine("sqlite://")
    with engine.begin() as connection:
        User.__table__.create(connection)
        module = migration(connection)
        module.upgrade(); module.upgrade()
        seed(connection)
        inspector = sa.inspect(connection)
        assert {c["name"] for c in inspector.get_columns("brain_chunks")} == set(BrainChunkORM.__table__.columns.keys())
        assert {i["name"] for i in inspector.get_indexes("brain_chunks")} == {i.name for i in BrainChunkORM.__table__.indexes}
        assert any(c["name"] == "uq_brain_chunk_user_source_ref" for c in inspector.get_unique_constraints("brain_chunks"))
        assert inspector.get_foreign_keys("brain_chunks")[0]["options"]["ondelete"] == "CASCADE"
        module.downgrade(); module.upgrade()
        assert connection.exec_driver_sql("SELECT chunk_text FROM brain_chunks").scalar_one() == "Preserve this"
    engine.dispose()


def test_existing_runtime_table_and_optional_vector_column_are_not_rewritten():
    engine = sa.create_engine("sqlite://")
    with engine.begin() as connection:
        Base.metadata.create_all(connection, tables=[User.__table__, BrainChunkORM.__table__])
        seed(connection)
        connection.exec_driver_sql("ALTER TABLE brain_chunks ADD COLUMN embedding TEXT")
        connection.exec_driver_sql("UPDATE brain_chunks SET embedding = '[1,0]'")
        before = dict(connection.exec_driver_sql("SELECT * FROM brain_chunks").mappings().one())
        connection.exec_driver_sql("DROP INDEX ix_brain_chunks_symbol")
        module = migration(connection)
        module.upgrade(); module.downgrade(); module.upgrade()
        after = dict(connection.exec_driver_sql("SELECT * FROM brain_chunks").mappings().one())
        assert after == before
        assert "ix_brain_chunks_symbol" in {i["name"] for i in sa.inspect(connection).get_indexes("brain_chunks")}
    engine.dispose()
