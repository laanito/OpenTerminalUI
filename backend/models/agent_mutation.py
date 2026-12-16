"""Owner-bound immutable mutation receipts and metadata-only operational audit."""
from sqlalchemy import BigInteger, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column
from backend.shared.db import Base


class AgentMutationReceipt(Base):
    __tablename__ = "agent_mutation_receipts"
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    operation_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    tool: Mapped[str] = mapped_column(String(64))
    target_id: Mapped[str] = mapped_column(String(36))
    request_hash: Mapped[str] = mapped_column(String(64))
    result_code: Mapped[str] = mapped_column(String(16))
    record_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    resource_revision: Mapped[int] = mapped_column(BigInteger)
    actor_client_id: Mapped[str] = mapped_column(String(128))
    actor_grant_id: Mapped[str] = mapped_column(String(36))
    committed_at: Mapped[int] = mapped_column(BigInteger)


class AgentMutationEvent(Base):
    __tablename__ = "agent_mutation_events"
    __table_args__ = (Index("ix_agent_mutation_events_owner_operation", "user_id", "operation_id", "created_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    operation_id: Mapped[str] = mapped_column(String(64))
    tool: Mapped[str] = mapped_column(String(64))
    kind: Mapped[str] = mapped_column(String(16))
    actor_client_id: Mapped[str] = mapped_column(String(128))
    actor_grant_id: Mapped[str] = mapped_column(String(36))
    created_at: Mapped[int] = mapped_column(BigInteger)


class PortfolioDeleteReview(Base):
    """Bounded expiring proof of reviewed source state; no source bodies or money."""
    __tablename__ = "portfolio_delete_reviews"
    __table_args__ = (Index("ix_portfolio_delete_reviews_owner_expiry", "user_id", "expires_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    portfolio_id: Mapped[str] = mapped_column(String(36))  # No source FK: reviews/receipts survive deletion.
    settings_revision: Mapped[int] = mapped_column(BigInteger)
    source_fingerprint: Mapped[str] = mapped_column(String(64))
    fingerprint_version: Mapped[int] = mapped_column(BigInteger, default=1)
    holdings_count: Mapped[int] = mapped_column(BigInteger)
    transactions_count: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[int] = mapped_column(BigInteger)
    expires_at: Mapped[int] = mapped_column(BigInteger)
    used_at: Mapped[int | None] = mapped_column(BigInteger, nullable=True)


class PortfolioOperationManifest(Base):
    """Immutable original outcome/context, not current ledger content or money."""
    __tablename__ = "portfolio_operation_manifests"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # Original transaction UUID.
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    portfolio_id: Mapped[str] = mapped_column(String(36))  # No source FK: recovery survives account deletion.
    version: Mapped[int] = mapped_column(BigInteger)
    type: Mapped[str] = mapped_column(String(16))
    lot_id: Mapped[str] = mapped_column(String(64))


class PortfolioEvidenceRepairContext(Base):
    """Original source/account authority for repair receipts, with no source FK."""
    __tablename__ = "portfolio_evidence_repair_contexts"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)  # Original opening transaction UUID.
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    portfolio_id: Mapped[str] = mapped_column(String(36))
