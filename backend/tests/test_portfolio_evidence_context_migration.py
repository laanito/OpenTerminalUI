"""Additive immutable context survives source deletion and binary rollback."""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    path=Path(__file__).resolve().parents[1]/"alembic/versions/0036_portfolio_evidence_context.py"
    spec=importlib.util.spec_from_file_location("operation_manifest_migration",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def test_upgrade_repeated_and_rollback_preserve_financial_rows_and_manifest():
    engine=sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT PRIMARY KEY, currency TEXT, starting_cash FLOAT)")
        db.exec_driver_sql("INSERT INTO users VALUES ('synthetic-owner')")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('synthetic-account','EUR',123.45)")
        before=tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())
        module=migration();assert len(module.revision)<=32
        module.op=Operations(MigrationContext.configure(db));module.upgrade()
        db.exec_driver_sql("INSERT INTO portfolio_evidence_repair_contexts VALUES ('transaction','synthetic-owner','synthetic-account')")
        module.upgrade();module.downgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())==before
        assert db.exec_driver_sql("SELECT COUNT(*) FROM portfolio_evidence_repair_contexts").scalar()==1
        assert [fk["referred_table"] for fk in sa.inspect(db).get_foreign_keys("portfolio_evidence_repair_contexts")]==["users"]


def test_model_and_migration_shapes_match():
    from backend.models import PortfolioEvidenceRepairContext, User
    from backend.shared.db import Base
    engine=sa.create_engine("sqlite://")
    Base.metadata.create_all(engine,tables=[User.__table__,PortfolioEvidenceRepairContext.__table__])
    with engine.begin() as db:
        module=migration();assert len(module.revision)<=32
        module.op=Operations(MigrationContext.configure(db));module.upgrade()
        assert {c["name"] for c in sa.inspect(db).get_columns("portfolio_evidence_repair_contexts")}==set(PortfolioEvidenceRepairContext.__table__.columns.keys())
