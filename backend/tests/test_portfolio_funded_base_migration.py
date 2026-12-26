"""Frozen additive audit storage; no account update/backfill or cascade to audit."""
import importlib.util
from datetime import date, datetime
from io import StringIO
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations


def migration():
    path = Path(__file__).resolve().parents[1] / "alembic/versions/0041_portfolio_funded_base.py"
    spec = importlib.util.spec_from_file_location("funded_base_migration", path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    assert module.down_revision == "0040_opening_cash_recovery" and len(module.revision) <= 32
    return module


def test_additive_repeat_and_downgrade_preserve_sources_and_original_audit():
    from backend.models import PortfolioFundedBaseChange as Change
    engine = sa.create_engine("sqlite://")
    with engine.begin() as db:
        db.exec_driver_sql("CREATE TABLE users (id VARCHAR(36) PRIMARY KEY)")
        db.exec_driver_sql("INSERT INTO users VALUES ('owner')")
        db.exec_driver_sql("CREATE TABLE portfolios (id TEXT PRIMARY KEY, currency VARCHAR(8), starting_cash FLOAT, revision BIGINT)")
        db.exec_driver_sql("INSERT INTO portfolios VALUES ('legacy','USD',123.45,7)")
        before = tuple(db.exec_driver_sql("SELECT * FROM portfolios").one())
        module = migration(); module.op = Operations(MigrationContext.configure(db)); module.upgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolios").one()) == before
        assert db.exec_driver_sql("SELECT COUNT(*) FROM portfolio_funded_base_changes").scalar() == 0
        values = dict(id="outcome", user_id="owner", portfolio_id="legacy", operation_id="synthetic",
            request_hash="hash", actor="actor", result_code="updated", before_currency="USD", after_currency="EUR",
            prior_settings_revision=7, resulting_settings_revision=8, source_fingerprint="fingerprint",
            intent="reporting_base_setting_only", reason="Synthetic review", opening_amount=123.45,
            origin_status="recorded", origin_currency="USD", origin_boundary=date(2026, 1, 1),
            evidence_revision=None, evidence_recorded_at=None, recorded_at=datetime(2026, 12, 1))
        db.execute(Change.__table__.insert().values(**values))
        audit = tuple(db.exec_driver_sql("SELECT * FROM portfolio_funded_base_changes").one())
        module.upgrade(); module.downgrade(); module.upgrade()
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolios").one()) == before
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolio_funded_base_changes").one()) == audit
        db.exec_driver_sql("DELETE FROM portfolios")
        assert tuple(db.exec_driver_sql("SELECT * FROM portfolio_funded_base_changes").one()) == audit
        inspector = sa.inspect(db)
        assert [fk["referred_table"] for fk in inspector.get_foreign_keys(Change.__tablename__)] == ["users"]
        actual = {c["name"]: (getattr(c["type"], "length", None), c["nullable"]) for c in inspector.get_columns(Change.__tablename__)}
        expected = {c.name: (getattr(c.type, "length", None), c.nullable) for c in Change.__table__.columns}
        assert actual == expected


def test_postgres_ddl_has_no_source_edits_or_account_fk(monkeypatch):
    module = migration()
    class Inspector:
        def get_table_names(self):return ["users", "portfolios"]
    monkeypatch.setattr(module.sa, "inspect", lambda bind: Inspector())
    output = StringIO()
    module.op = Operations(MigrationContext.configure(dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output}))
    module.upgrade(); module.downgrade(); sql = output.getvalue()
    assert "CREATE TABLE portfolio_funded_base_changes" in sql and "REFERENCES users" in sql
    assert "REFERENCES portfolios" not in sql and "UNIQUE (user_id, operation_id)" in sql
    assert not any(word in sql.upper() for word in ("UPDATE ", "INSERT ", "DELETE FROM", "DROP ", " DEFAULT ", "ALTER TABLE"))
