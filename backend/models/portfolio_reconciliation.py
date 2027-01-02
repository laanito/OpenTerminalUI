"""Private retained evidence, independent of active account and ledger rows."""
from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text, UniqueConstraint, event
from sqlalchemy.orm import Mapped, mapped_column

from backend.shared.db import Base


class PortfolioReconciliation(Base):
    __tablename__ = "portfolio_reconciliations"
    __table_args__ = (UniqueConstraint("user_id", "operation_id", name="uq_reconciliation_owner_operation"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    portfolio_id: Mapped[str] = mapped_column(String(36))
    operation_id: Mapped[str] = mapped_column(String(64))
    version: Mapped[int] = mapped_column(Integer)
    actor_client_id: Mapped[str] = mapped_column(String(128))
    actor_grant_id: Mapped[str] = mapped_column(String(36))
    request_hash: Mapped[str] = mapped_column(String(64))
    recorded_at: Mapped[int] = mapped_column(BigInteger)
    content_hash: Mapped[str] = mapped_column(String(64))
    payload_json: Mapped[str] = mapped_column(Text)


@event.listens_for(PortfolioReconciliation, "before_update")
@event.listens_for(PortfolioReconciliation, "before_delete")
def _reject_mutation(mapper, connection, target):
    raise ValueError("Reconciliation evidence is insert-only")
