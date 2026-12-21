"""Retained original recovery outcomes, independent of live account deletion."""
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.shared.db import Base


class PortfolioCashRecovery(Base):
    __tablename__ = "portfolio_cash_recoveries"
    __table_args__ = (UniqueConstraint("user_id", "operation_id", name="uq_cash_recovery_owner_operation"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    portfolio_id: Mapped[str] = mapped_column(String(36))  # No account FK: audit survives deletion.
    operation_id: Mapped[str] = mapped_column(String(64))
    request_hash: Mapped[str] = mapped_column(String(64))
    actor: Mapped[str] = mapped_column(String(128))
    result_code: Mapped[str] = mapped_column(String(16))
    prior_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    prior_revision: Mapped[int] = mapped_column(BigInteger)
    revision: Mapped[int] = mapped_column(BigInteger)
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(8))
    boundary_date: Mapped[date] = mapped_column(Date)
    provenance: Mapped[str] = mapped_column(String(2000))
    reason: Mapped[str] = mapped_column(String(2000))
    recorded_at: Mapped[datetime] = mapped_column(DateTime)
