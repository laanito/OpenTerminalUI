"""Original funded-base outcomes; retained independently of the live account."""
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.shared.db import Base


class PortfolioFundedBaseChange(Base):
    __tablename__ = "portfolio_funded_base_changes"
    __table_args__ = (UniqueConstraint("user_id", "operation_id", name="uq_funded_base_owner_operation"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    portfolio_id: Mapped[str] = mapped_column(String(36))  # No account FK: original audit survives deletion.
    operation_id: Mapped[str] = mapped_column(String(64))
    request_hash: Mapped[str] = mapped_column(String(64))
    actor: Mapped[str] = mapped_column(String(128))
    result_code: Mapped[str] = mapped_column(String(16))
    before_currency: Mapped[str] = mapped_column(String(8))
    after_currency: Mapped[str] = mapped_column(String(8))
    prior_settings_revision: Mapped[int] = mapped_column(BigInteger)
    resulting_settings_revision: Mapped[int] = mapped_column(BigInteger)
    source_fingerprint: Mapped[str] = mapped_column(String(64))
    intent: Mapped[str] = mapped_column(String(32))
    reason: Mapped[str] = mapped_column(String(2000))
    opening_amount: Mapped[float] = mapped_column(Float)
    origin_status: Mapped[str] = mapped_column(String(16))
    origin_currency: Mapped[str] = mapped_column(String(8))
    origin_boundary: Mapped[date] = mapped_column(Date)
    evidence_revision: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    evidence_recorded_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime)
