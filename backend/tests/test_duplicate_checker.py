from datetime import date
from decimal import Decimal

from models import Claim, ExpenseLineItem, Receipt, ReceiptExtraction
from services.policy_engine import run_claim_audit


def test_duplicate_bill_and_sha256_detection(test_db):
    c1 = Claim(
        claim_code="CLM-DUP-001", employee_id="E015",
        submission_date=date(2026, 12, 15), expense_date=date(2026, 12, 14),
        city="Hyderabad", category="Meals", trip_project_code="TR-101", business_purpose="Lunch",
    )
    test_db.add(c1)
    test_db.flush()
    r1 = Receipt(
        claim_id=c1.id, filename="r1.png", original_filename="r1.png",
        file_path="/tmp/r1.png", file_type="png", file_size=500, sha256_hash="samehash123", phash="0000000000000000",
    )
    test_db.add(r1)
    test_db.flush()
    test_db.add(ReceiptExtraction(
        receipt_id=r1.id, extraction_type="original", vendor_name="Paradise Biryani",
        bill_number="INV-9988", receipt_date=date(2026, 12, 14), total_amount=Decimal("500.00"),
    ))
    test_db.add(ExpenseLineItem(claim_id=c1.id, receipt_id=r1.id, description="Lunch", category="Meals", total_amount=Decimal("500.00"), expense_date=date(2026, 12, 14)))
    test_db.commit()
    run_claim_audit(test_db, c1)

    # Second claim with same bill number & sha256
    c2 = Claim(
        claim_code="CLM-DUP-002", employee_id="E016",
        submission_date=date(2026, 12, 16), expense_date=date(2026, 12, 14),
        city="Hyderabad", category="Meals", trip_project_code="TR-101", business_purpose="Lunch",
    )
    test_db.add(c2)
    test_db.flush()
    r2 = Receipt(
        claim_id=c2.id, filename="r2.png", original_filename="r2.png",
        file_path="/tmp/r2.png", file_type="png", file_size=500, sha256_hash="samehash123", phash="0000000000000001",
    )
    test_db.add(r2)
    test_db.flush()
    test_db.add(ReceiptExtraction(
        receipt_id=r2.id, extraction_type="original", vendor_name="Paradise Biryani",
        bill_number="INV-9988", receipt_date=date(2026, 12, 14), total_amount=Decimal("500.00"),
    ))
    test_db.add(ExpenseLineItem(claim_id=c2.id, receipt_id=r2.id, description="Lunch", category="Meals", total_amount=Decimal("500.00"), expense_date=date(2026, 12, 14)))
    test_db.commit()

    run2 = run_claim_audit(test_db, c2)
    assert run2.overall_outcome == "Possible Duplicate"
    assert len(c2.duplicate_matches) >= 1
