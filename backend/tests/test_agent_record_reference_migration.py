"""Add original record aliases without changing existing Notes receipt evidence."""
import importlib.util
import io
from pathlib import Path
import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def load(name):
    path=Path(__file__).resolve().parents[1]/"alembic/versions"/name
    spec=importlib.util.spec_from_file_location(name.replace('.','_'),path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def test_original_receipt_hash_actor_revision_survive_reference_upgrade_and_downgrade():
    engine=sa.create_engine("sqlite://")
    baseline=load("0028_agent_mutation_receipts.py");new=load("0031_agent_record_reference.py")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("INSERT INTO users VALUES ('owner')")
        ops=Operations(MigrationContext.configure(db));baseline.op=new.op=ops
        baseline.upgrade()
        db.exec_driver_sql("INSERT INTO agent_mutation_receipts VALUES ('owner','op','notes_upsert_external','target','original-hash','created',7,'client','grant',123)")
        new.upgrade();new.upgrade();new.downgrade()
        row=db.exec_driver_sql("SELECT request_hash,resource_revision,actor_client_id,committed_at,record_id FROM agent_mutation_receipts").one()
        assert tuple(row)==('original-hash',7,'client',123,None)
        db.exec_driver_sql("UPDATE agent_mutation_receipts SET record_id=42")
        new.upgrade();new.downgrade()
        assert db.exec_driver_sql("SELECT record_id FROM agent_mutation_receipts").scalar_one()==42
    engine.dispose()


def test_record_reference_postgres_ddl_is_nullable_metadata_only(monkeypatch):
    module=load("0031_agent_record_reference.py");output=io.StringIO()
    module.op=Operations(MigrationContext.configure(dialect_name="postgresql",opts={"as_sql":True,"output_buffer":output}))
    class Inspector:
        def get_columns(self,table):return [{"name":"operation_id"}]
    monkeypatch.setattr(module.sa,"inspect",lambda _:Inspector())
    module.upgrade();module.downgrade()
    sql=output.getvalue()
    assert "ADD COLUMN record_id BIGINT" in sql and "NOT NULL" not in sql
    assert all(word not in sql for word in ('DROP ','UPDATE ','DELETE ','FOREIGN KEY'))
    assert len(module.revision)<=32 and module.down_revision=='0030_journal_domain'
