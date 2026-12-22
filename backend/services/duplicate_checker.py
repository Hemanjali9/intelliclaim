from decimal import Decimal
from typing import List, Optional

import imagehash
from sqlalchemy.orm import Session

from models import Claim, DuplicateMatch, Receipt, ReceiptExtraction


def _get_effective_extraction(receipt: Receipt) -> Optional[ReceiptExtraction]:
    if not receipt.extractions:
        return None
    corrected = [e for e in receipt.extractions if e.extraction_type == "corrected"]
    if corrected:
        return sorted(corrected, key=lambda x: x.id, reverse=True)[0]
    return sorted(receipt.extractions, key=lambda x: x.id, reverse=True)[0]


def check_duplicates_for_claim(
    db: Session,
    claim: Claim,
    phash_max_distance: int = 8,
) -> List[DuplicateMatch]:
    """
    Detect duplicates across all historical claims in the database using:
    1. SHA-256 exact file hash
    2. Perceptual ImageHash (pHash) Hamming distance
    3. Bill number match
    4. Vendor + Date + Total Amount match
    """
    # Clear unresolved previous matches for this claim before re-checking
    db.query(DuplicateMatch).filter(DuplicateMatch.claim_id == claim.id).delete()

    other_receipts = (
        db.query(Receipt)
        .filter(Receipt.claim_id.isnot(None), Receipt.claim_id != claim.id)
        .all()
    )

    matches: List[DuplicateMatch] = []
    seen_pairs = set()

    for cur_rec in claim.receipts:
        cur_ext = _get_effective_extraction(cur_rec)
        cur_bill = (cur_ext.bill_number or "").strip().lower() if cur_ext and cur_ext.bill_number else None
        cur_vendor = (cur_ext.vendor_name or "").strip().lower() if cur_ext and cur_ext.vendor_name else None
        cur_date = cur_ext.receipt_date if cur_ext else claim.expense_date
        cur_amt = Decimal(str(cur_ext.total_amount)) if cur_ext and cur_ext.total_amount is not None else None

        for other in other_receipts:
            other_ext = _get_effective_extraction(other)
            other_bill = (other_ext.bill_number or "").strip().lower() if other_ext and other_ext.bill_number else None
            other_vendor = (other_ext.vendor_name or "").strip().lower() if other_ext and other_ext.vendor_name else None
            other_date = other_ext.receipt_date if other_ext else (other.claim.expense_date if other.claim else None)
            other_amt = Decimal(str(other_ext.total_amount)) if other_ext and other_ext.total_amount is not None else None

            reasons = []
            sim_score: Optional[float] = None

            if cur_rec.sha256_hash and other.sha256_hash and cur_rec.sha256_hash == other.sha256_hash:
                reasons.append("Exact file match (SHA-256)")
                sim_score = 1.0

            if cur_rec.phash and other.phash:
                try:
                    dist = imagehash.hex_to_hash(cur_rec.phash) - imagehash.hex_to_hash(other.phash)
                    if dist <= phash_max_distance:
                        sim = round(max(0.0, 1.0 - (dist / 64.0)), 3)
                        if "Exact file match (SHA-256)" not in reasons:
                            reasons.append(f"Visually similar receipt image (pHash distance {dist})")
                        sim_score = max(sim_score or 0.0, sim)
                except Exception:
                    pass

            if cur_bill and other_bill and cur_bill == other_bill:
                reasons.append(f"Duplicate bill number ({cur_ext.bill_number})")

            if (
                cur_vendor
                and other_vendor
                and cur_vendor == other_vendor
                and cur_date is not None
                and other_date is not None
                and cur_date == other_date
                and cur_amt is not None
                and other_amt is not None
                and cur_amt == other_amt
            ):
                reasons.append(f"Same vendor, date ({cur_date}), and amount (₹{cur_amt})")

            if reasons:
                pair_key = (cur_rec.id, other.id)
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)
                dm = DuplicateMatch(
                    claim_id=claim.id,
                    receipt_id=cur_rec.id,
                    matching_receipt_id=other.id,
                    matching_claim_id=other.claim_id,
                    vendor_name=cur_ext.vendor_name if cur_ext else None,
                    bill_number=cur_ext.bill_number if cur_ext else None,
                    receipt_date=cur_date,
                    amount=cur_amt,
                    match_reason="; ".join(reasons),
                    similarity_score=sim_score,
                    resolved=False,
                )
                db.add(dm)
                matches.append(dm)

    db.flush()
    return matches
