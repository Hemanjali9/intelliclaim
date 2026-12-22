import json
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from config import Config  # noqa: E402
from database import SessionLocal, init_db  # noqa: E402
from models import (  # noqa: E402
    ApplicationSetting,
    Claim,
    Employee,
    ExpenseLineItem,
    Policy,
    PolicyVersion,
    TripProject,
)
from services.policy_engine import resolve_city_tier, run_claim_audit  # noqa: E402


def seed_all():
    init_db()
    db = SessionLocal()
    try:
        # 1. Seed Employees from T3 Data (sample_data/employees.json)
        with open(ROOT_DIR / "sample_data" / "employees.json", "r", encoding="utf-8") as f:
            employees = json.load(f)
        emp_count = 0
        for e in employees:
            if not db.query(Employee).filter(Employee.employee_id == e["employee_id"]).first():
                db.add(Employee(**e))
                emp_count += 1
        db.commit()

        # 2. Seed Trips & Projects from T3 Data (sample_data/trips_projects.json)
        with open(ROOT_DIR / "sample_data" / "trips_projects.json", "r", encoding="utf-8") as f:
            trips = json.load(f)
        trip_count = 0
        for t in trips:
            if not db.query(TripProject).filter(TripProject.code == t["code"]).first():
                db.add(TripProject(
                    code=t["code"],
                    type=t["type"],
                    name=t["name"],
                    city=t["city"],
                    start_date=date.fromisoformat(t["start_date"]),
                    end_date=date.fromisoformat(t["end_date"]),
                    employee_id=t.get("employee_id"),
                ))
                trip_count += 1
        db.commit()

        # 3. Seed Meridian Services Policies (P1-P12)
        with open(BACKEND_DIR / "policies" / "default_policies.json", "r", encoding="utf-8") as f:
            policies = json.load(f)
        pol_count = 0
        for p in policies:
            if not db.query(Policy).filter(Policy.policy_id == p["policy_id"]).first():
                pol = Policy(
                    policy_id=p["policy_id"],
                    name=p["name"],
                    description=p["description"],
                    category=p["category"],
                    rule_type=p["rule_type"],
                    conditions_json=p["conditions"],
                    parameters_json=p["parameters"],
                    effective_date=date.fromisoformat(Config.REFERENCE_DATE),
                    is_active=p["is_active"],
                    version=1,
                )
                db.add(pol)
                db.flush()
                db.add(PolicyVersion(
                    policy_db_id=pol.id,
                    policy_id=pol.policy_id,
                    version=1,
                    snapshot_json=p,
                    changed_by="System Seed",
                    change_reason="Initial Meridian Services policy",
                ))
                pol_count += 1
        db.commit()

        # 4. Seed Application Settings
        if not db.query(ApplicationSetting).filter(ApplicationSetting.key == "app_preferences").first():
            db.add(ApplicationSetting(
                key="app_preferences",
                value_json={
                    "interface_language": "en",
                    "default_currency": "INR",
                    "auto_translate_receipts": True,
                    "company_name": "Meridian Services Pvt Ltd",
                    "company_gstin": "36AAAAA0000A1Z5",
                    "reference_date": Config.REFERENCE_DATE,
                },
            ))
            db.commit()

        # 5. Seed synthetic demo claims linked to master employees & trips/projects
        # (T3 Instructions explicitly states no sample receipts are provided; these are labeled is_synthetic=True)
        if db.query(Claim).count() == 0:
            demo_claims = [
                {
                    "claim_code": "CLM-2026-0001",
                    "employee_id": "E001",
                    "submission_date": date(2026, 12, 10),
                    "expense_date": date(2026, 12, 8),
                    "city": "Hyderabad",
                    "category": "Hotel",
                    "trip_project_code": "TR-101",
                    "business_purpose": "Client workshop hotel stay in Hyderabad",
                    "employee_note": "2 nights stay at Novotel Hitec City",
                    "trip_nights": 2,
                    "items": [
                        {"description": "Hotel Room Charges (2 nights)", "category": "Hotel", "base": "10400.00", "gst": "1248.00", "total": "11648.00"},
                    ],
                },
                {
                    "claim_code": "CLM-2026-0002",
                    "employee_id": "E002",
                    "submission_date": date(2026, 12, 12),
                    "expense_date": date(2026, 12, 10),
                    "city": "Pune",
                    "category": "Meals",
                    "trip_project_code": "TR-102",
                    "business_purpose": "Go-live support meals in Pune",
                    "employee_note": "Lunch and dinner during go-live",
                    "items": [
                        {"description": "Lunch & Dinner - Vaishali Restaurant", "category": "Meals", "base": "1100.00", "gst": "55.00", "total": "1155.00"},
                    ],
                },
                {
                    "claim_code": "CLM-2026-0003",
                    "employee_id": "E003",
                    "submission_date": date(2026, 12, 16),
                    "expense_date": date(2026, 12, 14),
                    "city": "Nagpur",
                    "category": "Local Travel",
                    "trip_project_code": "TR-103",
                    "business_purpose": "Site audit local cab travel",
                    "employee_note": "నాగపూర్ సైట్ ఆడిట్ క్యాబ్ ఛార్జీలు (Nagpur site audit cab)",
                    "items": [
                        {"description": "Uber & Auto Airport Transfers", "category": "Local Travel", "base": "1350.00", "gst": "0.00", "total": "1350.00"},
                    ],
                },
                {
                    "claim_code": "CLM-2026-0004",
                    "employee_id": "E004",
                    "submission_date": date(2026, 12, 20),
                    "expense_date": date(2026, 11, 10),
                    "city": "Hyderabad",
                    "category": "Hotel",
                    "trip_project_code": "PR-201",
                    "business_purpose": "Retail analytics project workshop",
                    "employee_note": "Includes minibar item on bill",
                    "trip_nights": 1,
                    "items": [
                        {"description": "Room Tariff (1 night)", "category": "Hotel", "base": "5000.00", "gst": "600.00", "total": "5600.00"},
                        {"description": "Minibar & Beer", "category": "Not Reimbursable", "base": "900.00", "gst": "162.00", "total": "1062.00", "prohibited": True},
                    ],
                },
            ]

            for dc in demo_claims:
                norm_city, tier = resolve_city_tier(dc["city"])
                c = Claim(
                    claim_code=dc["claim_code"],
                    employee_id=dc["employee_id"],
                    submission_date=dc["submission_date"],
                    expense_date=dc["expense_date"],
                    city=norm_city,
                    city_tier=tier,
                    category=dc["category"],
                    trip_project_code=dc["trip_project_code"],
                    business_purpose=dc["business_purpose"],
                    employee_note=dc["employee_note"],
                    trip_nights=dc.get("trip_nights"),
                    is_synthetic=True,
                )
                db.add(c)
                db.flush()
                total = Decimal("0.00")
                for it in dc["items"]:
                    t_amt = Decimal(it["total"])
                    db.add(ExpenseLineItem(
                        claim_id=c.id,
                        description=it["description"],
                        category=it["category"],
                        quantity=1,
                        unit_price=t_amt,
                        amount_before_gst=Decimal(it["base"]),
                        gst_amount=Decimal(it["gst"]),
                        total_amount=t_amt,
                        expense_date=dc["expense_date"],
                        city=norm_city,
                        is_prohibited=it.get("prohibited", False),
                        has_receipt=True,
                    ))
                    total += t_amt
                c.claimed_amount = total
                db.commit()
                run_claim_audit(db, c, actor="Initial Seed Audit")

        print(f"Seeded {emp_count} employees, {trip_count} trips/projects, {pol_count} policies.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_all()
