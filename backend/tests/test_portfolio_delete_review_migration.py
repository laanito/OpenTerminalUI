"""Frozen additive deletion-review metadata preserves every financial row."""
import importlib.util
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    path=Path(__file__).resolve().parents[1]/"alembic/versions/0034_portfolio_delete_reviews.py"
    spec=importlib.util.spec_from_file_location("delete_review_migration",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def test_upgrade_repeat_and_binary_rollback_preserve_financial_data_and_review_evidence():
    engine=sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("INSERT INTO users VALUES ('synthetic-owner')")
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT PRIMARY KEY, currency TEXT, starting_cash FLOAT)")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('synthetic-account', 'EUR', 123.45)")
        before=tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())
        module=migration();module.op=Operations(MigrationContext.configure(db));module.upgrade()
        db.exec_driver_sql("INSERT INTO portfolio_delete_reviews VALUES ('review', 'synthetic-owner', 'synthetic-account', 1, 'hash', 1, 2, 3, 10, 610, NULL)")
        module.upgrade();module.downgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())==before
        assert db.exec_driver_sql("SELECT COUNT(*) FROM portfolio_delete_reviews").scalar()==1
        fks=sa.inspect(db).get_foreign_keys("portfolio_delete_reviews")
        assert [fk["referred_table"] for fk in fks]==["users"]


def test_model_and_migration_shapes_match_without_source_foreign_key():
    from backend.models import PortfolioDeleteReview, User
    from backend.shared.db import Base
    engine=sa.create_engine("sqlite://")
    Base.metadata.create_all(engine,tables=[User.__table__,PortfolioDeleteReview.__table__])
    with engine.begin() as db:
        module=migration();module.op=Operations(MigrationContext.configure(db));module.upgrade()
        assert {c["name"] for c in sa.inspect(db).get_columns("portfolio_delete_reviews")}==set(PortfolioDeleteReview.__table__.columns.keys())
        assert len(sa.inspect(db).get_indexes("portfolio_delete_reviews"))==1
