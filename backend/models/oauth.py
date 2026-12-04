"""OAuth persistence, separate from browser sessions and legacy API keys.

Times are integer UTC epoch seconds on both SQLite and PostgreSQL. All secrets
are SHA-256 digests of high-entropy values; no verifier or bearer value is stored.
"""
from __future__ import annotations

from sqlalchemy import BigInteger, ForeignKey, ForeignKeyConstraint, Index, Integer, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from backend.shared.db import Base


class OAuthClient(Base):
    __tablename__ = "oauth_clients"
    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    redirect_uris: Mapped[list] = mapped_column(JSON)
    scopes: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[int] = mapped_column(BigInteger)
    disabled_at: Mapped[int | None] = mapped_column(BigInteger)


class OAuthGrant(Base):
    __tablename__ = "oauth_grants"
    __table_args__ = (Index("ix_oauth_grants_owner", "user_id", "created_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"))
    client_id: Mapped[str] = mapped_column(String(128), ForeignKey("oauth_clients.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(128))
    issuer: Mapped[str] = mapped_column(String(512))
    resource: Mapped[str] = mapped_column(String(512))
    scopes: Mapped[list] = mapped_column(JSON)
    # None = all owned accounts, [] = no account access. Never infer ownership.
    portfolio_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[int] = mapped_column(BigInteger)
    expires_at: Mapped[int] = mapped_column(BigInteger)
    revoked_at: Mapped[int | None] = mapped_column(BigInteger)
    revision: Mapped[int] = mapped_column(Integer, default=1)


class OAuthCode(Base):
    __tablename__ = "oauth_codes"
    __table_args__ = (UniqueConstraint("grant_id", "digest", name="uq_oauth_code_grant_digest"),)
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    grant_id: Mapped[str] = mapped_column(String(36), ForeignKey("oauth_grants.id", ondelete="CASCADE"), index=True)
    redirect_uri: Mapped[str] = mapped_column(String(512))
    challenge: Mapped[str] = mapped_column(String(43))
    created_at: Mapped[int] = mapped_column(BigInteger)
    expires_at: Mapped[int] = mapped_column(BigInteger)
    consumed_at: Mapped[int | None] = mapped_column(BigInteger)


class OAuthTokenFamily(Base):
    __tablename__ = "oauth_token_families"
    __table_args__ = (ForeignKeyConstraint(["grant_id", "code_digest"], ["oauth_codes.grant_id", "oauth_codes.digest"], ondelete="CASCADE", name="fk_oauth_family_grant_code"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    grant_id: Mapped[str] = mapped_column(String(36), ForeignKey("oauth_grants.id", ondelete="CASCADE"), index=True)
    code_digest: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[int] = mapped_column(BigInteger)
    expires_at: Mapped[int] = mapped_column(BigInteger)
    revoked_at: Mapped[int | None] = mapped_column(BigInteger)


class OAuthAccessToken(Base):
    __tablename__ = "oauth_access_tokens"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    family_id: Mapped[str] = mapped_column(String(36), ForeignKey("oauth_token_families.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[int] = mapped_column(BigInteger)


class OAuthRefreshToken(Base):
    __tablename__ = "oauth_refresh_tokens"
    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    family_id: Mapped[str] = mapped_column(String(36), ForeignKey("oauth_token_families.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[int] = mapped_column(BigInteger)
    consumed_at: Mapped[int | None] = mapped_column(BigInteger)


class OAuthAuditEvent(Base):
    __tablename__ = "oauth_audit_events"
    __table_args__ = (Index("ix_oauth_audit_grant_time", "grant_id", "occurred_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    grant_id: Mapped[str] = mapped_column(String(36), ForeignKey("oauth_grants.id", ondelete="CASCADE"))
    event: Mapped[str] = mapped_column(String(32))
    occurred_at: Mapped[int] = mapped_column(BigInteger)


class OAuthConsentRequest(Base):
    __tablename__ = "oauth_consent_requests"
    __table_args__ = (Index("ix_oauth_consent_client_expiry", "client_id", "expires_at"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    client_id: Mapped[str] = mapped_column(String(128), ForeignKey("oauth_clients.id", ondelete="CASCADE"))
    browser_digest: Mapped[str] = mapped_column(String(64))
    owner_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True)
    csrf_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    issuer: Mapped[str] = mapped_column(String(512))
    resource: Mapped[str] = mapped_column(String(512))
    redirect_uri: Mapped[str] = mapped_column(String(512))
    challenge: Mapped[str] = mapped_column(String(43))
    state: Mapped[str] = mapped_column(String(512))
    scopes: Mapped[list] = mapped_column(JSON)
    expires_at: Mapped[int] = mapped_column(BigInteger)
    consumed_at: Mapped[int | None] = mapped_column(BigInteger)
