"""Frozen additive base-setting outcomes preserve source data through rollback."""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def test_frozen_upgrade_repeat_and_binary_rollback_retain_original_outcomes():
    path=Path(__file__).resolve().parents[1]/"alembic/versions/0038_portfolio_base_currency.py"
    spec=importlib.util.spec_from_file_location("base_currency_migration",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    assert module.down_revision=="0037_portfolio_currency_repairs" and len(module.revision)<=32
    engine=sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT PRIMARY KEY, currency TEXT, starting_cash FLOAT)")
        db.exec_driver_sql("INSERT INTO users VALUES ('synthetic-owner')")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('synthetic-account','USD',123.45)")
        before=tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())
        module.op=Operations(MigrationContext.configure(db));module.upgrade()
        db.exec_driver_sql("INSERT INTO portfolio_base_currency_manifests VALUES ('manifest','synthetic-owner','synthetic-account','USD','EUR',1,2,'Synthetic base setting')")
        module.upgrade();module.downgrade();module.upgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())==before
        db.exec_driver_sql("DELETE FROM portfolios")
        assert db.exec_driver_sql("SELECT COUNT(*) FROM portfolio_base_currency_manifests").scalar()==1
        assert [fk["referred_table"] for fk in sa.inspect(db).get_foreign_keys("portfolio_base_currency_manifests")]==["users"]
        columns={c["name"]:c for c in sa.inspect(db).get_columns("portfolio_base_currency_manifests")}
        expected={"id":(36,False),"user_id":(36,False),"portfolio_id":(36,False),"before_currency":(8,False),"after_currency":(8,False),"reason":(2000,False),"prior_settings_revision":(None,False),"resulting_settings_revision":(None,False)}
        assert {k:(getattr(c["type"],"length",None),c["nullable"]) for k,c in columns.items()}==expected
        from backend.models import PortfolioBaseCurrencyManifest
        assert {c.name:(getattr(c.type,"length",None),c.nullable) for c in PortfolioBaseCurrencyManifest.__table__.columns}==expected
