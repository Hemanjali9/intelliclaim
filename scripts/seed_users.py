"""
Development-only idempotent user seeding script for IntelliClaim AI.
Preserves all existing employees, claims, receipts, and policies.
Does NOT expose or overwrite existing production credentials.

Usage:
    python scripts/seed_users.py
"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from database import SessionLocal, init_db
from models import Employee, User
from services.auth_service import ROLE_EMPLOYEE, ROLE_FINANCE, hash_password


def seed_dev_users() -> None:
    init_db()
    emp_pw = os.environ.get("DEV_SEED_EMPLOYEE_PASSWORD") or "Employee@123"
    fin_pw = os.environ.get("DEV_SEED_FINANCE_PASSWORD") or "Finance@123"

    db = SessionLocal()
    try:
        # Finance Executive account (linked to E028 Rahul Verghese, Finance Head)
        fin_emp = db.query(Employee).filter(Employee.employee_id == "E028").first()
        fin_email = "finance@meridian.com"
        existing_fin = db.query(User).filter(User.email == fin_email).first()
        if not existing_fin:
            db.add(User(
                employee_id="E028" if fin_emp else None,
                full_name=fin_emp.name if fin_emp else "Anita Sharma",
                email=fin_email,
                password_hash=hash_password(fin_pw),
                role=ROLE_FINANCE,
                department=fin_emp.department if fin_emp else "Finance",
                designation=fin_emp.designation if fin_emp else "Finance Executive",
                is_active=True,
            ))
            print(f"[CREATED] FINANCE_EXECUTIVE: {fin_email}")
        else:
            print(f"[EXISTS]  FINANCE_EXECUTIVE: {fin_email}")

        # Employee accounts (first 5 employees from existing dataset + manager E029)
        target_ids = ["E001", "E002", "E003", "E004", "E005", "E029"]
        for emp_id in target_ids:
            emp = db.query(Employee).filter(Employee.employee_id == emp_id).first()
            if not emp:
                continue
            email = emp.email.strip().lower()
            existing = db.query(User).filter(User.email == email).first()
            if not existing:
                db.add(User(
                    employee_id=emp.employee_id,
                    full_name=emp.name,
                    email=email,
                    password_hash=hash_password(emp_pw),
                    role=ROLE_EMPLOYEE,
                    department=emp.department,
                    designation=emp.designation,
                    is_active=True,
                ))
                print(f"[CREATED] EMPLOYEE: {email} ({emp.employee_id} - {emp.name})")
            else:
                print(f"[EXISTS]  EMPLOYEE: {email}")

        db.commit()
        total = db.query(User).count()
        print(f"Done. Total users in database: {total}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_dev_users()
