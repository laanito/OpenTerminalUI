from __future__ import annotations

import re
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from passlib.context import CryptContext
from pydantic import BaseModel, ConfigDict, SecretStr
from sqlalchemy.orm import Session

from backend.api.deps import get_db
from backend.auth.deps import get_current_user
from backend.auth.jwt import browser_credential_version, create_access_token, create_refresh_token, decode_token, refresh_expiry_utc
from backend.models.user import RefreshToken, User, UserRole

router = APIRouter(prefix="/api/auth", tags=["auth"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterRequest(BaseModel):
    email: str
    password: str
    # NOTE: role is intentionally NOT accepted from the registration payload.
    # All accounts start as VIEWER. Role elevation must be done by an admin.


class LoginRequest(BaseModel):
    email: str
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: SecretStr
    new_password: SecretStr


class UserResponse(BaseModel):
    id: str
    email: str
    role: UserRole
    created_at: datetime
    last_login: datetime | None = None


class TokenPairResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


def _normalize_email(email: str) -> str:
    return email.strip().lower()


def _validate_email(email: str) -> None:
    if not _EMAIL_RE.match(email):
        raise HTTPException(status_code=400, detail="Invalid email format")


def _validate_password(password: str) -> None:
    if len(password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    # bcrypt only supports up to 72 bytes of input.
    try:
        byte_length = len(password.encode("utf-8"))
    except UnicodeEncodeError as exc:
        raise HTTPException(status_code=400, detail="Password must be valid UTF-8") from exc
    if byte_length > 72:
        raise HTTPException(status_code=400, detail="Password must be at most 72 bytes")


def _build_token_pair(db: Session, user: User) -> TokenPairResponse:
    jti = secrets.token_hex(16)
    access = create_access_token(subject=user.id, email=user.email, role=user.role.value,
        credential_version=browser_credential_version(user.id, user.hashed_password))
    refresh = create_refresh_token(subject=user.id, email=user.email, role=user.role.value, jti=jti)

    db.add(
        RefreshToken(
            user_id=user.id,
            jti=jti,
            expires_at=refresh_expiry_utc(),
            revoked_at=None,
        )
    )
    db.commit()
    return TokenPairResponse(access_token=access, refresh_token=refresh)


@router.post("/register", response_model=UserResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> UserResponse:
    email = _normalize_email(payload.email)
    _validate_email(email)
    _validate_password(payload.password)

    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        email=email,
        hashed_password=pwd_context.hash(payload.password),
        role=UserRole.VIEWER,  # Always start as VIEWER; role escalation is admin-only
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse(
        id=user.id,
        email=user.email,
        role=user.role,
        created_at=user.created_at,
        last_login=user.last_login,
    )


@router.post("/login", response_model=TokenPairResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenPairResponse:
    email = _normalize_email(payload.email)
    user = db.query(User).filter(User.email == email).first()
    if not user or not pwd_context.verify(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    user.last_login = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()

    return _build_token_pair(db, user)


@router.post("/refresh", response_model=TokenPairResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)) -> TokenPairResponse:
    try:
        decoded = decode_token(payload.refresh_token)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc

    if str(decoded.get("type") or "") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token type")

    user_id = str(decoded.get("sub") or "").strip()
    jti = str(decoded.get("jti") or "").strip()
    if not user_id or not jti:
        raise HTTPException(status_code=401, detail="Malformed refresh token")

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    row = db.query(RefreshToken).filter(RefreshToken.jti == jti, RefreshToken.user_id == user_id).first()
    if not row:
        raise HTTPException(status_code=401, detail="Refresh token not recognized")
    if row.revoked_at is not None:
        raise HTTPException(status_code=401, detail="Refresh token already used")
    if row.expires_at < datetime.now(timezone.utc).replace(tzinfo=None):
        raise HTTPException(status_code=401, detail="Refresh token expired")

    row.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()

    return _build_token_pair(db, user)


@router.post(
    "/forgot-access",
    deprecated=True,
    status_code=410,
    summary="Unverified password recovery is unavailable",
    responses={410: {"description": "Recovery retired; no account reads or writes"}},
)
def forgot_access() -> None:
    # Fail closed even for old clients: no body parsing, account lookup or write.
    raise HTTPException(status_code=410, detail="Self-service password recovery is unavailable. Contact the host administrator.")


@router.post("/change-password", status_code=204, responses={
    400: {"description": "New password does not meet the password policy"},
    401: {"description": "A valid access token is required"},
    403: {"description": "Current password verification failed"},
    409: {"description": "Another password change invalidated this request"},
})
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Change only the authenticated account after current-password verification."""
    current_password = payload.current_password.get_secret_value()
    new_password = payload.new_password.get_secret_value()
    stored_hash = current_user.hashed_password
    try:
        verified = bool(stored_hash) and len(current_password.encode("utf-8")) <= 72 and pwd_context.verify(current_password, stored_hash)
    except (ValueError, TypeError):
        verified = False
    if not verified:
        raise HTTPException(status_code=403, detail="Current password is incorrect")
    _validate_password(new_password)

    replace_password(db, current_user, new_password)


def replace_password(db: Session, user: User, new_password: str) -> None:
    """Transactional mutation shared by verified HTTP changes and trusted-host recovery.

    This is not an HTTP route. Callers must establish authority before calling.
    """
    _validate_password(new_password)
    stored_hash = user.hashed_password
    # Compare-and-set prevents a stale request overwriting a newer password.
    changed = db.query(User).filter(User.id == user.id, User.hashed_password == stored_hash).update(
        {User.hashed_password: pwd_context.hash(new_password)}, synchronize_session=False,
    )
    if changed != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Password changed during this request. Sign in again.")
    db.query(RefreshToken).filter(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None)).update(
        {RefreshToken.revoked_at: datetime.now(timezone.utc).replace(tzinfo=None)},
        synchronize_session=False,
    )
    from backend.models.oauth import OAuthGrant, OAuthConsentRequest, OAuthAuditEvent
    from uuid import uuid4
    epoch = int(datetime.now(timezone.utc).timestamp())
    grants = db.query(OAuthGrant.id).filter(OAuthGrant.user_id == user.id, OAuthGrant.revoked_at.is_(None)).all()
    db.query(OAuthGrant).filter(OAuthGrant.user_id == user.id, OAuthGrant.revoked_at.is_(None)).update(
        {OAuthGrant.revoked_at: epoch, OAuthGrant.revision: OAuthGrant.revision + 1}, synchronize_session=False)
    db.query(OAuthConsentRequest).filter(OAuthConsentRequest.owner_id == user.id, OAuthConsentRequest.consumed_at.is_(None)).update(
        {OAuthConsentRequest.consumed_at: epoch}, synchronize_session=False)
    db.add_all([OAuthAuditEvent(id=str(uuid4()), grant_id=grant_id, event="owner_credentials_changed", occurred_at=epoch) for grant_id, in grants])
    db.commit()
