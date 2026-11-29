"""Explicit trusted-host recovery of selected, unassigned legacy fund holdings.

No HTTP claim route or automatic assignment. Run interactively after verifying
ownership: python -m scripts.assign_legacy_mutual_funds
"""
from __future__ import annotations
import json
import sys
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from backend.models.core import PortfolioMutualFundHolding
from backend.models.user import User
from backend.shared.db import SessionLocal


def assign_legacy(db: Session, owner_id: str, ids: list[str]) -> int:
    if not ids or len(ids) != len(set(ids)) or any(not value.strip() for value in ids):
        raise ValueError("Select distinct explicit legacy holding IDs")
    if db.get(User, owner_id) is None:
        raise ValueError("Target account not found")
    count = db.query(PortfolioMutualFundHolding).filter(
        PortfolioMutualFundHolding.id.in_(ids), PortfolioMutualFundHolding.user_id.is_(None),
    ).update({PortfolioMutualFundHolding.user_id: owner_id}, synchronize_session=False)
    if count != len(ids):
        db.rollback()
        raise ValueError("A selected holding is missing or already assigned; no assignments committed")
    db.commit()
    return count


def main() -> int:
    if not sys.stdin.isatty():
        print("Assignment requires an interactive trusted-host terminal.", file=sys.stderr)
        return 1
    print("Independently verify the rightful owner. No automatic first-user/admin assignment is performed.")
    try:
        with SessionLocal() as db:
            rows = db.query(PortfolioMutualFundHolding).filter(PortfolioMutualFundHolding.user_id.is_(None)).order_by(PortfolioMutualFundHolding.id).limit(100).all()
            if not rows:
                print("No unassigned legacy holdings found.")
                return 0
            print("Up to 100 unassigned rows (rerun after a reviewed assignment for further rows):")
            for row in rows:
                print(json.dumps({"id": row.id, "scheme": row.scheme_name, "units": row.units, "average_nav": row.avg_nav}, ensure_ascii=True))
            email = input("Verified owner's account email: ").strip().lower()
            owner = db.query(User).filter(User.email == email).first()
            if owner is None:
                raise ValueError("Target account not found")
            ids = [value.strip() for value in input("Explicit comma-separated holding IDs: ").split(",")]
            selected = db.query(PortfolioMutualFundHolding).filter(PortfolioMutualFundHolding.id.in_(ids), PortfolioMutualFundHolding.user_id.is_(None)).all()
            if not ids or len(ids) != len(set(ids)) or len(selected) != len(ids):
                raise ValueError("Select distinct existing unassigned holding IDs")
            print("Review selected rows:")
            for row in selected:
                print(json.dumps({"id": row.id, "scheme": row.scheme_name, "units": row.units, "average_nav": row.avg_nav}, ensure_ascii=True))
            expected = f"ASSIGN {len(ids)} TO {email}"
            if input(f"Type {expected} to commit: ") != expected:
                print("Cancelled; no assignments committed.")
                return 1
            count = assign_legacy(db, owner.id, ids)
            print(f"Assigned {count} selected holdings. Financial values and IDs are unchanged.")
            return 0
    except ValueError as exc:
        print(f"Assignment not completed: {exc}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("Database operation failed; assignment was not confirmed. Inspect ownership before retrying.", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("\nAssignment cancelled.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("No command-line arguments accepted; run interactively.")
    raise SystemExit(main())
