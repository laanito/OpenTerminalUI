"""Interactive recovery for trusted host operators after verifying account ownership.

Run from the configured backend environment: python -m scripts.reset_password
Passwords are prompted securely, never accepted as command-line arguments.
"""
from __future__ import annotations

import getpass
import sys
import warnings

from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.equity.routes.auth import replace_password
from backend.models.user import User
from backend.shared.db import SessionLocal


def reset_password(db: Session, email: str, new_password: str) -> None:
    user = db.query(User).filter(User.email == email.strip().lower()).first()
    if user is None:
        raise ValueError("Account not found")
    replace_password(db, user, new_password)


def main() -> int:
    if not sys.stdin.isatty():
        print("Recovery requires an interactive terminal on the trusted backend host.", file=sys.stderr)
        return 1
    print("Use only after independently verifying the account owner's identity.")
    try:
        email = input("Account email: ")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            password = getpass.getpass("New password: ")
            confirmation = getpass.getpass("Confirm new password: ")
        if password != confirmation:
            print("Passwords do not match. No changes made.", file=sys.stderr)
            return 1
        with SessionLocal() as db:
            reset_password(db, email, password)
    except getpass.GetPassWarning:
        print("Secure password input is unavailable. Recovery cancelled.", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("Database operation failed. Recovery was not confirmed.", file=sys.stderr)
        return 1
    except (HTTPException, ValueError) as exc:
        detail = exc.detail if isinstance(exc, HTTPException) else str(exc)
        print(f"Recovery not completed: {detail}", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nRecovery cancelled.", file=sys.stderr)
        return 1
    print("Password reset; stored refresh tokens and agent grants revoked. Access tokens retain their normal expiry (up to 15 minutes).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("No command-line arguments are accepted. Run interactively; do not pass passwords as arguments.")
    raise SystemExit(main())
