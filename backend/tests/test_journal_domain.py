"""Shared service transaction/revision contract without an HTTP adapter."""
from datetime import datetime
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.orm.exc import StaleDataError
from backend.models.journal import JournalEntry
from backend.services.journal_writes import JournalEntryCreate, JournalEntryUpdate, JournalError, create_entry, update_entry


@pytest.fixture
def domain(tmp_path):
    engine=create_engine(f"sqlite:///{tmp_path/'journal-domain.db'}")
    JournalEntry.__table__.create(engine)
    yield sessionmaker(engine,expire_on_commit=False)
    engine.dispose()


def payload():
    return JournalEntryCreate(symbol="BTC-USD",direction="SHORT",entry_date=datetime(2026,1,1),entry_price=100,quantity=.125,fees=.01,monetary_currency="USD")


def test_service_flushes_without_committing_and_rollback_removes_whole_change(domain):
    with domain() as db:
        row=create_entry(db,"owner",payload())
        assert row.id and row.resource_id and row.revision==1
        db.rollback()
    with domain() as db: assert db.scalar(select(JournalEntry.id)) is None


def test_shared_owner_close_reopen_and_optional_clear_rules(domain):
    with domain.begin() as db: row=create_entry(db,"owner",payload());id=row.id
    with domain.begin() as db:
        with pytest.raises(JournalError) as error: update_entry(db,"other",id,JournalEntryUpdate(notes="Foreign"))
        assert error.value.status==404
        row=update_entry(db,"owner",id,JournalEntryUpdate(exit_price=90,exit_date=datetime(2026,1,2),expected_revision=1))
        assert row.pnl==pytest.approx(1.24) and row.revision==2
    with domain.begin() as db:
        row=update_entry(db,"owner",id,JournalEntryUpdate(clear_exit=True,notes=None,tags=None,monetary_currency=None,expected_revision=2))
        assert row.exit_price is None and row.pnl is None and row.notes is None and row.tags==[] and row.monetary_currency is None


def test_orm_versioning_rejects_stale_uncoordinated_writer(domain):
    with domain.begin() as db: row=create_entry(db,"owner",payload());id=row.id
    with domain() as first, domain() as second:
        stale=first.get(JournalEntry,id)
        current=second.get(JournalEntry,id)
        current.notes="New view";second.commit()
        stale.notes="Old view"
        with pytest.raises(StaleDataError):first.commit()
    with domain() as db: assert db.get(JournalEntry,id).notes=="New view"
