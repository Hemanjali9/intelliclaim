from datetime import date
from decimal import Decimal

from models import Claim, ExpenseLineItem, Receipt, ReceiptExtraction
from services.policy_engine import run_claim_audit


def _make_claim(db, emp_id="E001", exp_date=date(2026, 12, 15), sub_date=date(2026, 12, 20),
                city="Hyderabad", category="Meals", trip_code="TR-101", purpose="Client workshop",
                nights=None):
    c = Claim(
        claim_code=f"CLM-TEST-{db.query(Claim).count() + 1:04d}",
        employee_id=emp_id,
        submission_date=sub_date,
        expense_date=exp_date,
        city=city,
        category=category,
        trip_project_code=trip_code,
        business_purpose=purpose,
        trip_nights=nights,
    )
    db.add(c)
    db.flush()
    return c


def test_p1_submission_window_stale_and_valid(test_db):
    c_ok = _make_claim(test_db, exp_date=date(2026, 12, 1), sub_date=date(2026, 12, 20))
    test_db.add(ExpenseLineItem(claim_id=c_ok.id, description="Lunch", category="Meals", total_amount=Decimal("400.00"), expense_date=c_ok.expense_date, has_receipt=True))
    test_db.commit()
    run1 = run_claim_audit(test_db, c_ok)
    assert run1.overall_outcome == "Within Policy"

    c_late = _make_claim(test_db, exp_date=date(2026, 10, 1), sub_date=date(2026, 12, 20))
    test_db.add(ExpenseLineItem(claim_id=c_late.id, description="Lunch", category="Meals", total_amount=Decimal("400.00"), expense_date=c_late.expense_date, has_receipt=True))
    test_db.commit()
    run2 = run_claim_audit(test_db, c_late)
    assert run2.overall_outcome == "Needs Info"


def test_p2_receipt_required_and_monthly_cap(test_db):
    c1 = _make_claim(test_db, emp_id="E005")
    test_db.add(ExpenseLineItem(claim_id=c1.id, description="Tea", category="Meals", total_amount=Decimal("250.00"), expense_date=c1.expense_date, has_receipt=False))
    test_db.commit()
    assert run_claim_audit(test_db, c1).overall_outcome == "Needs Info"

    # Multiple small no-receipt items crossing 1000/month
    for i in range(5):
        ci = _make_claim(test_db, emp_id="E006", exp_date=date(2026, 12, 10 + i))
        test_db.add(ExpenseLineItem(claim_id=ci.id, description="Auto", category="Local Travel", total_amount=Decimal("200.00"), expense_date=ci.expense_date, has_receipt=False))
        test_db.commit()
        assert run_claim_audit(test_db, ci).overall_outcome == "Within Policy"

    c_over = _make_claim(test_db, emp_id="E006", exp_date=date(2026, 12, 18))
    test_db.add(ExpenseLineItem(claim_id=c_over.id, description="Snacks", category="Meals", total_amount=Decimal("150.00"), expense_date=c_over.expense_date, has_receipt=False))
    test_db.commit()
    assert run_claim_audit(test_db, c_over).overall_outcome == "Over Limit"


def test_p3_hotel_tiers_and_gst_exclusion(test_db):
    # Tier 1 Hyderabad: 5500/night excl GST. 5500 + 660 GST = 6160 -> Within Policy!
    c1 = _make_claim(test_db, city="Hyderabad", category="Hotel", nights=1)
    test_db.add(ExpenseLineItem(
        claim_id=c1.id, description="Hotel Room", category="Hotel",
        amount_before_gst=Decimal("5500.00"), gst_amount=Decimal("660.00"), total_amount=Decimal("6160.00"),
        expense_date=c1.expense_date, city="Hyderabad", has_receipt=True,
    ))
    test_db.commit()
    assert run_claim_audit(test_db, c1).overall_outcome == "Within Policy"

    # Tier 2 Pune: 4000/night excl GST. 4800 base -> Over Limit
    c2 = _make_claim(test_db, city="Pune", category="Hotel", nights=1)
    test_db.add(ExpenseLineItem(
        claim_id=c2.id, description="Pune Hotel", category="Hotel",
        amount_before_gst=Decimal("4800.00"), gst_amount=Decimal("576.00"), total_amount=Decimal("5376.00"),
        expense_date=c2.expense_date, city="Pune", has_receipt=True,
    ))
    test_db.commit()
    run2 = run_claim_audit(test_db, c2)
    assert run2.overall_outcome == "Over Limit"
    assert run2.excess_amount == Decimal("800.00")


def test_p4_meals_daily_aggregation_and_hotel_breakfast(test_db):
    # Two meal claims on same date in Hyderabad (Tier 1 limit 1000): 600 + 550 = 1150 -> Over Limit
    c1 = _make_claim(test_db, emp_id="E007", exp_date=date(2026, 12, 15), city="Hyderabad", category="Meals")
    test_db.add(ExpenseLineItem(claim_id=c1.id, description="Lunch", category="Meals", total_amount=Decimal("600.00"), expense_date=c1.expense_date, city="Hyderabad"))
    test_db.commit()
    assert run_claim_audit(test_db, c1).overall_outcome == "Within Policy"

    c2 = _make_claim(test_db, emp_id="E007", exp_date=date(2026, 12, 15), city="Hyderabad", category="Meals")
    test_db.add(ExpenseLineItem(claim_id=c2.id, description="Dinner", category="Meals", total_amount=Decimal("550.00"), expense_date=c2.expense_date, city="Hyderabad"))
    test_db.commit()
    assert run_claim_audit(test_db, c2).overall_outcome == "Over Limit"

    # Hotel with breakfast_included=True blocks separate breakfast on same day
    c_hotel = _make_claim(test_db, emp_id="E008", exp_date=date(2026, 12, 16), city="Pune", category="Hotel", nights=1)
    rec = Receipt(claim_id=c_hotel.id, filename="h.jpg", original_filename="h.jpg", file_path="/tmp/h.jpg", file_type="jpg", file_size=100, sha256_hash="abc123")
    test_db.add(rec)
    test_db.flush()
    test_db.add(ReceiptExtraction(receipt_id=rec.id, extraction_type="original", receipt_date=date(2026, 12, 16), breakfast_included=True, company_gstin="36AAAAA0000A1Z5", employee_name="Ayesha Siddiqui"))
    test_db.add(ExpenseLineItem(claim_id=c_hotel.id, receipt_id=rec.id, description="Hotel", category="Hotel", amount_before_gst=Decimal("3500"), total_amount=Decimal("3920"), expense_date=date(2026, 12, 16)))
    test_db.commit()
    run_claim_audit(test_db, c_hotel)

    c_bf = _make_claim(test_db, emp_id="E008", exp_date=date(2026, 12, 16), city="Pune", category="Meals")
    test_db.add(ExpenseLineItem(claim_id=c_bf.id, description="Breakfast", category="Meals", total_amount=Decimal("250.00"), expense_date=date(2026, 12, 16), is_breakfast=True))
    test_db.commit()
    assert run_claim_audit(test_db, c_bf).overall_outcome == "Not Reimbursable"


def test_p5_p6_p7_p8_p9_p11_p12(test_db):
    # P6 Local travel > 1500/day
    c_cab = _make_claim(test_db, emp_id="E009", category="Local Travel")
    test_db.add(ExpenseLineItem(claim_id=c_cab.id, description="Full day cab", category="Local Travel", total_amount=Decimal("1800.00"), expense_date=c_cab.expense_date))
    test_db.commit()
    assert run_claim_audit(test_db, c_cab).overall_outcome == "Over Limit"

    # P8 Laundry <= 3 nights -> Not Reimbursable
    c_laun = _make_claim(test_db, emp_id="E010", category="Laundry", nights=2)
    test_db.add(ExpenseLineItem(claim_id=c_laun.id, description="Laundry", category="Laundry", total_amount=Decimal("300.00"), expense_date=c_laun.expense_date))
    test_db.commit()
    assert run_claim_audit(test_db, c_laun).overall_outcome == "Not Reimbursable"

    # P9 Partial reimbursement (Hotel + Alcohol)
    c_mix = _make_claim(test_db, emp_id="E011", category="Hotel", nights=1)
    test_db.add(ExpenseLineItem(claim_id=c_mix.id, description="Room", category="Hotel", amount_before_gst=Decimal("3500"), total_amount=Decimal("3920"), expense_date=c_mix.expense_date))
    test_db.add(ExpenseLineItem(claim_id=c_mix.id, description="Craft Beer", category="Not Reimbursable", total_amount=Decimal("600"), expense_date=c_mix.expense_date, is_prohibited=True))
    test_db.commit()
    run_mix = run_claim_audit(test_db, c_mix)
    assert run_mix.overall_outcome == "Not Reimbursable"
    assert run_mix.eligible_amount == Decimal("3920.00")
    assert run_mix.non_reimbursable_amount == Decimal("600.00")

    # P11 Missing business purpose & trip
    c_nopurp = _make_claim(test_db, emp_id="E012", trip_code=None, purpose=None)
    test_db.add(ExpenseLineItem(claim_id=c_nopurp.id, description="Cab", category="Local Travel", total_amount=Decimal("300"), expense_date=c_nopurp.expense_date))
    test_db.commit()
    assert run_claim_audit(test_db, c_nopurp).overall_outcome == "Needs Info"

    # P12 > 25,000 monthly requires Finance Head approval
    c_big = _make_claim(test_db, emp_id="E013", category="Intercity Travel")
    test_db.add(ExpenseLineItem(claim_id=c_big.id, description="Team Travel", category="Intercity Travel", total_amount=Decimal("26000.00"), expense_date=c_big.expense_date))
    test_db.commit()
    run_big = run_claim_audit(test_db, c_big)
    assert run_big.requires_finance_head_approval is True
