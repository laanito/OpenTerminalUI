"""Original import outcomes, retained independently of deletable Journal records."""
from sqlalchemy import BigInteger, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from backend.shared.db import Base


class JournalImportBatch(Base):
    __tablename__ = "journal_import_batches"
    __table_args__ = (CheckConstraint("row_count >= 1 AND row_count <= 20", name="ck_journal_import_row_count"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    row_count: Mapped[int] = mapped_column(Integer)


class JournalImportRow(Base):
    __tablename__ = "journal_import_rows"
    batch_id: Mapped[str] = mapped_column(String(36), ForeignKey("journal_import_batches.id", ondelete="CASCADE"), primary_key=True)
    row_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    resource_id: Mapped[str] = mapped_column(String(36), unique=True)
    record_id: Mapped[int] = mapped_column(BigInteger)
    resource_revision: Mapped[int] = mapped_column(BigInteger)
