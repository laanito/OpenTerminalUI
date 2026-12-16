"""Frozen additive currency audit schema preserves financial rows and recovery."""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    path=Path(__file__).resolve().parents[1]/"alembic/versions/0037_portfolio_currency_repairs.py"
    spec=importlib.util.spec_from_file_location("currency_manifest_migration",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def test_additive_repeat_safe_upgrade_and_binary_rollback_retain_audit():
    engine=sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT PRIMARY KEY, currency TEXT, starting_cash FLOAT)")
        db.exec_driver_sql("INSERT INTO users VALUES ('synthetic-owner')")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('synthetic-account','EUR',123.45)")
        before=tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())
        module=migration()
        assert module.down_revision=="0036_portfolio_evidence_context" and len(module.revision)<=32
        module.op=Operations(MigrationContext.configure(db));module.upgrade()
        db.exec_driver_sql("INSERT INTO portfolio_currency_repair_manifests VALUES ('manifest','synthetic-owner','synthetic-account','source','transaction',NULL,'EUR',NULL,'GBP','Synthetic repair')")
        module.upgrade();module.downgrade();module.upgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())==before
        db.exec_driver_sql("DELETE FROM portfolios")
        assert db.exec_driver_sql("SELECT COUNT(*) FROM portfolio_currency_repair_manifests").scalar()==1
        assert [fk["referred_table"] for fk in sa.inspect(db).get_foreign_keys("portfolio_currency_repair_manifests")]==["users"]
        columns={c["name"]:c for c in sa.inspect(db).get_columns("portfolio_currency_repair_manifests")}
        expected={"id":(36,False),"user_id":(36,False),"portfolio_id":(36,False),"source_id":(36,False),"source_kind":(16,False),"reason":(2000,False),**{key:(8,True) for key in ("before_currency","after_currency","before_fees_currency","after_fees_currency")}}
        assert {key:(c["type"].length,c["nullable"]) for key,c in columns.items()}==expected
        from backend.models import PortfolioCurrencyRepairManifest
        assert {c.name:(c.type.length,c.nullable) for c in PortfolioCurrencyRepairManifest.__table__.columns}==expected
