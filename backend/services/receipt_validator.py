import re
from decimal import Decimal
from typing import Dict, List

from schemas.receipt_schema import ReceiptExtractionSchema


_ONES = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
}
_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
    "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}
_SCALES = {"hundred": 100, "thousand": 1000, "lakh": 100000, "lakhs": 100000, "crore": 10000000}


def parse_indian_amount_words(words: str) -> Decimal | None:
    if not words:
        return None
    tokens = re.findall(r"[a-z]+", words.lower())
    if not tokens:
        return None
    total = 0
    current = 0
    matched_any = False
    for tok in tokens:
        if tok in ("rupees", "rupee", "inr", "only", "and", "paise"):
            continue
        if tok in _ONES:
            current += _ONES[tok]
            matched_any = True
        elif tok in _TENS:
            current += _TENS[tok]
            matched_any = True
        elif tok == "hundred":
            current = (current or 1) * 100
            matched_any = True
        elif tok in ("thousand", "lakh", "lakhs", "crore"):
            total += (current or 1) * _SCALES[tok]
            current = 0
            matched_any = True
    if not matched_any:
        return None
    return Decimal(total + current).quantize(Decimal("0.01"))


_KNOWN_POLICY_CATEGORIES = {
    "Hotel", "Meals", "Client Meals", "Local Travel", "Intercity Travel", "Laundry", "Not Reimbursable"
}


def validate_extraction(extraction: ReceiptExtractionSchema) -> Dict[str, List[str]]:
    """
    Validate extracted fields for missing mandatory values, unknown categories,
    GST math mismatches, and amount-in-words contradictions.
    """
    missing = list(extraction.missing_fields or [])
    warnings = list(extraction.warnings or [])

    if not extraction.vendor_name and "vendor_name" not in missing:
        missing.append("vendor_name")
    if not extraction.receipt_date and "receipt_date" not in missing:
        missing.append("receipt_date")
    if extraction.total_amount is None and "total_amount" not in missing:
        missing.append("total_amount")
    if not extraction.bill_number and "bill_number" not in missing:
        missing.append("bill_number")

    # Flag unfamiliar or uncategorized receipts for human review (never discard them)
    cat = (extraction.expense_category or "").strip()
    if not cat or cat not in _KNOWN_POLICY_CATEGORIES:
        warnings.append(
            f"Unrecognized or generic expense category ('{cat or 'None'}'); flagged for finance review."
        )

    # GST math check
    if (
        extraction.total_amount is not None
        and extraction.amount_before_gst is not None
        and extraction.gst_amount is not None
    ):
        expected = (extraction.amount_before_gst + extraction.gst_amount).quantize(Decimal("0.01"))
        if abs(expected - extraction.total_amount) > Decimal("2.00"):
            warnings.append(
                f"GST mismatch: base ({extraction.amount_before_gst}) + GST ({extraction.gst_amount}) = {expected}, "
                f"but total is {extraction.total_amount}."
            )

    # Amount in words check
    if extraction.amount_in_words and extraction.total_amount is not None:
        parsed_words = parse_indian_amount_words(extraction.amount_in_words)
        if parsed_words is not None and abs(parsed_words - extraction.total_amount) > Decimal("1.00"):
            warnings.append(
                f"Amount-in-words mismatch: words say ₹{parsed_words}, numeric total is ₹{extraction.total_amount}."
            )

    return {"missing_fields": sorted(set(missing)), "warnings": list(dict.fromkeys(warnings))}
