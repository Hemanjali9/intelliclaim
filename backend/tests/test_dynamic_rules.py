from datetime import date
from decimal import Decimal

from models import Claim, ExpenseLineItem, Policy
from services.policy_engine import run_claim_audit


def test_dynamic_policy_modify_create_and_reaudit(test_db):
    # Create a claim for Meals ₹900 in Hyderabad (within default ₹1,000 Tier 1 limit)
    c = Claim(
        claim_code="CLM-DYN-001",
        employee_id="E014",
        submission_date=date(2026, 12, 20),
        expense_date=date(2026, 12, 18),
        city="Hyderabad",
        category="Meals",
        trip_project_code="TR-101",
        business_purpose="Dynamic policy test",
    )
    test_db.add(c)
    test_db.flush()
    test_db.add(ExpenseLineItem(
        claim_id=c.id, description="Dinner", category="Meals",
        total_amount=Decimal("900.00"), expense_date=date(2026, 12, 18), city="Hyderabad",
    ))
    test_db.commit()

    run1 = run_claim_audit(test_db, c)
    assert run1.overall_outcome == "Within Policy"

    # 1. Modify P4 Tier 1 limit from 1000 -> 700
    p4 = test_db.query(Policy).filter(Policy.policy_id == "P4").first()
    p4.parameters_json = {"tier_1": 700, "tier_2": 600, "tier_3": 500}
    p4.version += 1
    test_db.commit()

    run2 = run_claim_audit(test_db, c)
    assert run2.overall_outcome == "Over Limit"
    assert run2.excess_amount == Decimal("200.00")

    # 2. Add a brand new dynamic rule: Meals > 800 => Not Reimbursable
    new_pol = Policy(
        policy_id="R99",
        name="Strict Meal Cap",
        description="Meals above 800 are not reimbursable",
        category="Meals",
        rule_type="amount_greater_than",
        conditions_json={"category": "Meals"},
        parameters_json={"threshold": 800, "outcome": "Not Reimbursable"},
        is_active=True,
        version=1,
    )
    test_db.add(new_pol)
    test_db.commit()

    run3 = run_claim_audit(test_db, c)
    assert run3.overall_outcome == "Not Reimbursable"
