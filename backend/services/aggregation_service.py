from datetime import date
from decimal import Decimal
from sqlalchemy import extract
from sqlalchemy.orm import Session

from models import Claim, ExpenseLineItem, Receipt, ReceiptExtraction


def get_daily_category_total(
    db: Session,
    employee_id: str,
    target_date: date,
    category: str,
    exclude_claim_id: int | None = None,
) -> Decimal:
    """Sum total_amount (incl. GST) for an employee, date, and category across all non-rejected claims."""
    if not target_date:
        return Decimal("0.00")

    query = (
        db.query(ExpenseLineItem)
        .join(Claim, ExpenseLineItem.claim_id == Claim.id)
        .filter(
            Claim.employee_id == employee_id,
            Claim.final_decision != "Rejected",
            ExpenseLineItem.category == category,
            ExpenseLineItem.expense_date == target_date,
        )
    )
    if exclude_claim_id is not None:
        query = query.filter(Claim.id != exclude_claim_id)

    total = Decimal("0.00")
    for item in query.all():
        total += Decimal(str(item.total_amount or 0))
    return total.quantize(Decimal("0.01"))


def get_monthly_no_receipt_total(
    db: Session,
    employee_id: str,
    target_date: date,
    exclude_claim_id: int | None = None,
) -> Decimal:
    """Sum no-receipt expenses for an employee in the same year & month."""
    if not target_date:
        return Decimal("0.00")

    query = (
        db.query(ExpenseLineItem)
        .join(Claim, ExpenseLineItem.claim_id == Claim.id)
        .filter(
            Claim.employee_id == employee_id,
            Claim.final_decision != "Rejected",
            ExpenseLineItem.has_receipt.is_(False),
            extract("year", ExpenseLineItem.expense_date) == target_date.year,
            extract("month", ExpenseLineItem.expense_date) == target_date.month,
        )
    )
    if exclude_claim_id is not None:
        query = query.filter(Claim.id != exclude_claim_id)

    total = Decimal("0.00")
    for item in query.all():
        total += Decimal(str(item.total_amount or 0))
    return total.quantize(Decimal("0.01"))


def get_monthly_employee_total(
    db: Session,
    employee_id: str,
    target_date: date,
    exclude_claim_id: int | None = None,
) -> Decimal:
    """Sum total claimed_amount for an employee in the same year & month."""
    if not target_date:
        return Decimal("0.00")

    query = db.query(Claim).filter(
        Claim.employee_id == employee_id,
        Claim.final_decision != "Rejected",
        extract("year", Claim.expense_date) == target_date.year,
        extract("month", Claim.expense_date) == target_date.month,
    )
    if exclude_claim_id is not None:
        query = query.filter(Claim.id != exclude_claim_id)

    total = Decimal("0.00")
    for c in query.all():
        total += Decimal(str(c.claimed_amount or 0))
    return total.quantize(Decimal("0.01"))


def has_hotel_breakfast_on_date(
    db: Session,
    employee_id: str,
    target_date: date,
) -> bool:
    """Check if any hotel receipt for this employee on target_date has breakfast_included=True."""
    if not target_date:
        return False

    receipts = (
        db.query(Receipt)
        .join(Claim, Receipt.claim_id == Claim.id)
        .filter(
            Claim.employee_id == employee_id,
            Claim.final_decision != "Rejected",
        )
        .all()
    )
    for rec in receipts:
        if not rec.extractions:
            continue
        corrected = [e for e in rec.extractions if e.extraction_type == "corrected"]
        ext = sorted(corrected or rec.extractions, key=lambda x: x.id, reverse=True)[0]
        rec_date = ext.receipt_date or (rec.claim.expense_date if rec.claim else None)
        if ext.breakfast_included and rec_date == target_date:
            return True
    return False
