import json
from datetime import date
from decimal import Decimal
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from config import Config
from models import (
    ApprovalRecord,
    AuditHistory,
    AuditResult,
    AuditRun,
    Claim,
    Employee,
    ExpenseLineItem,
    Policy,
    Receipt,
    ReceiptExtraction,
)
from services.aggregation_service import (
    get_daily_category_total,
    get_monthly_employee_total,
    get_monthly_no_receipt_total,
    has_hotel_breakfast_on_date,
)
from services.duplicate_checker import check_duplicates_for_claim
from services.dynamic_rule_engine import evaluate_custom_policy
from services.receipt_validator import parse_indian_amount_words

OUTCOME_PRECEDENCE = {
    "Not Reimbursable": 5,
    "Possible Duplicate": 4,
    "Needs Info": 3,
    "Over Limit": 2,
    "Within Policy": 1,
}


@lru_cache(maxsize=1)
def _load_city_tiers() -> Dict[str, Any]:
    path = Config.POLICIES_DIR / "city_tiers.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def resolve_city_tier(city: Optional[str]) -> Tuple[Optional[str], int]:
    if not city or not city.strip():
        return None, 3
    data = _load_city_tiers()
    raw = city.strip()
    lower = raw.lower()
    aliases = data.get("aliases", {})
    normalized = aliases.get(lower, raw)

    for c in data.get("tier_1", []):
        if c.lower() == normalized.lower():
            return c, 1
    for c in data.get("tier_2", []):
        if c.lower() == normalized.lower():
            return c, 2
    return normalized, 3


def _get_effective_extraction(receipt: Optional[Receipt]) -> Optional[ReceiptExtraction]:
    if not receipt or not receipt.extractions:
        return None
    corrected = [e for e in receipt.extractions if e.extraction_type == "corrected"]
    return sorted(corrected or receipt.extractions, key=lambda x: x.id, reverse=True)[0]


def _pick_higher_precedence(current: str, candidate: str) -> str:
    return candidate if OUTCOME_PRECEDENCE.get(candidate, 0) > OUTCOME_PRECEDENCE.get(current, 0) else current


def run_claim_audit(db: Session, claim: Claim, actor: str = "System") -> AuditRun:
    """
    Deterministic policy engine evaluating P1-P12 + any active dynamic policies.
    Uses Decimal arithmetic exclusively.
    """
    policies_list: List[Policy] = db.query(Policy).filter(Policy.is_active.is_(True)).all()
    policies: Dict[str, Policy] = {p.policy_id: p for p in policies_list}
    version_summary = {p.policy_id: p.version for p in policies_list}

    # Normalize city & tier
    norm_city, tier = resolve_city_tier(claim.city)
    if norm_city:
        claim.city = norm_city
    claim.city_tier = tier

    # Mark previous audit runs as not latest
    db.query(AuditRun).filter(AuditRun.claim_id == claim.id, AuditRun.is_latest.is_(True)).update({"is_latest": False})

    # Duplicate check (P10)
    p10 = policies.get("P10")
    phash_dist = int((p10.parameters_json or {}).get("phash_max_distance", 8)) if p10 else 8
    dup_matches = check_duplicates_for_claim(db, claim, phash_max_distance=phash_dist) if (p10 and p10.is_active) else []

    ref_date = claim.submission_date or date.fromisoformat(Config.REFERENCE_DATE)
    target_date = claim.expense_date or ref_date

    # Monthly totals
    current_claim_total = sum(
        (Decimal(str(li.total_amount or 0)) for li in claim.line_items),
        Decimal("0.00"),
    )
    if current_claim_total == Decimal("0.00"):
        current_claim_total = Decimal(str(claim.claimed_amount or 0))
    monthly_emp_total = get_monthly_employee_total(db, claim.employee_id, target_date, exclude_claim_id=claim.id)
    monthly_emp_total_with_current = (monthly_emp_total + current_claim_total).quantize(Decimal("0.01"))
    prior_no_receipt_total = get_monthly_no_receipt_total(db, claim.employee_id, target_date, exclude_claim_id=claim.id)

    # Track running daily & monthly aggregates within this claim
    running_meals_by_date: Dict[date, Decimal] = {}
    running_travel_by_date: Dict[date, Decimal] = {}
    running_no_receipt = prior_no_receipt_total

    # Ensure there is at least one line item if claim has claimed_amount > 0
    items: List[ExpenseLineItem] = list(claim.line_items)
    if not items and Decimal(str(claim.claimed_amount or 0)) > 0:
        synthetic_item = ExpenseLineItem(
            claim_id=claim.id,
            description=claim.business_purpose or f"{claim.category or 'Expense'} claim",
            category=claim.category or "Other",
            quantity=1,
            unit_price=claim.claimed_amount,
            amount_before_gst=claim.claimed_amount,
            gst_amount=Decimal("0.00"),
            total_amount=claim.claimed_amount,
            expense_date=claim.expense_date,
            city=claim.city,
            has_receipt=len(claim.receipts) > 0,
        )
        db.add(synthetic_item)
        db.flush()
        items = [synthetic_item]

    audit_run = AuditRun(
        claim_id=claim.id,
        policy_version_summary=version_summary,
        overall_outcome="Within Policy",
        is_latest=True,
    )
    db.add(audit_run)
    db.flush()

    total_claimed = Decimal("0.00")
    total_eligible = Decimal("0.00")
    total_excess = Decimal("0.00")
    total_non_reimb = Decimal("0.00")
    overall_outcome = "Within Policy"

    def add_result(
        line_item_id: Optional[int],
        policy_id: str,
        outcome: str,
        claimed_amt: Decimal,
        allowed_amt: Decimal,
        elig_amt: Decimal,
        exc_amt: Decimal,
        explanation: str,
        action: Optional[str] = None,
    ):
        db.add(
            AuditResult(
                audit_run_id=audit_run.id,
                claim_id=claim.id,
                line_item_id=line_item_id,
                policy_id=policy_id,
                outcome=outcome,
                claimed_amount=claimed_amt.quantize(Decimal("0.01")),
                allowed_amount=allowed_amt.quantize(Decimal("0.01")),
                eligible_amount=elig_amt.quantize(Decimal("0.01")),
                excess_amount=exc_amt.quantize(Decimal("0.01")),
                explanation=explanation,
                required_action=action,
            )
        )

    # Claim-level checks: P1 (Submission Window) & P11 (Business Purpose) & P10 (Duplicates)
    claim_level_needs_info: List[str] = []
    p1 = policies.get("P1")
    if p1 and p1.is_active:
        max_days = int((p1.parameters_json or {}).get("max_days", 30))
        if not claim.expense_date:
            claim_level_needs_info.append("Expense date is missing.")
            add_result(None, "P1", "Needs Info", Decimal("0"), Decimal("0"), Decimal("0"), Decimal("0"),
                       "Expense date is missing; cannot verify 30-day submission window.", "Provide expense date")
        else:
            delay_days = (ref_date - claim.expense_date).days
            if delay_days > max_days:
                claim_level_needs_info.append(f"Submitted {delay_days} days after expense (limit {max_days} days).")
                add_result(None, "P1", "Needs Info", Decimal(str(claim.claimed_amount or 0)), Decimal("0"),
                           Decimal(str(claim.claimed_amount or 0)), Decimal("0"),
                           f"Claim submitted {delay_days} days after expense date ({claim.expense_date}), exceeding {max_days}-day window. Manager approval required.",
                           "Manager approval for late submission")

    p11 = policies.get("P11")
    if p11 and p11.is_active:
        if not (claim.trip_project_code and claim.trip_project_code.strip()) and not (claim.business_purpose and claim.business_purpose.strip()):
            claim_level_needs_info.append("Missing trip, client, or project business purpose.")
            add_result(None, "P11", "Needs Info", Decimal("0"), Decimal("0"), Decimal("0"), Decimal("0"),
                       "Every claim must name a trip, client, or project.", "Add trip/client/project and business purpose")

    if dup_matches:
        overall_outcome = _pick_higher_precedence(overall_outcome, "Possible Duplicate")
        for dm in dup_matches:
            add_result(
                None,
                "P10",
                "Possible Duplicate",
                Decimal(str(dm.amount or 0)),
                Decimal("0"),
                Decimal("0"),
                Decimal("0"),
                f"Possible duplicate with Claim #{dm.matching_claim_id}: {dm.match_reason}",
                "Finance executive must verify duplicate warning",
            )

    # Evaluate each line item
    for item in items:
        item_total = Decimal(str(item.total_amount or 0)).quantize(Decimal("0.01"))
        item_base = Decimal(str(item.amount_before_gst or item_total)).quantize(Decimal("0.01"))
        item_gst = Decimal(str(item.gst_amount or 0)).quantize(Decimal("0.01"))
        item_date = item.expense_date or claim.expense_date
        _, item_tier = resolve_city_tier(item.city or claim.city)
        ext = _get_effective_extraction(item.receipt)

        total_claimed += item_total
        item_outcome = "Within Policy"
        item_elig = item_total
        item_excess = Decimal("0.00")
        item_non_reimb = Decimal("0.00")

        # 0. Check amount-in-words contradiction or missing extraction fields
        if ext:
            if ext.amount_in_words and ext.total_amount is not None:
                parsed_w = parse_indian_amount_words(ext.amount_in_words)
                if parsed_w is not None and abs(parsed_w - Decimal(str(ext.total_amount))) > Decimal("1.00"):
                    item_outcome = _pick_higher_precedence(item_outcome, "Needs Info")
                    add_result(item.id, "VALIDATION", "Needs Info", item_total, item_total, item_total, Decimal("0"),
                               f"Amount-in-words (₹{parsed_w}) does not match numeric total (₹{ext.total_amount}).",
                               "Verify receipt amount manually")

        # 1. P9: Prohibited / Not Reimbursable
        p9 = policies.get("P9")
        prohibited_kw = (p9.conditions_json or {}).get("keywords", []) if p9 else []
        desc_lower = (item.description or "").lower()
        cat_lower = (item.category or "").lower()
        is_prohibited = item.is_prohibited or cat_lower == "not reimbursable" or any(kw in desc_lower for kw in prohibited_kw)
        if p9 and p9.is_active and is_prohibited:
            item_outcome = _pick_higher_precedence(item_outcome, "Not Reimbursable")
            item_elig = Decimal("0.00")
            item_excess = Decimal("0.00")
            item_non_reimb = item_total
            add_result(item.id, "P9", "Not Reimbursable", item_total, Decimal("0"), Decimal("0"), Decimal("0"),
                       f"'{item.description}' falls under non-reimbursable items (alcohol, tobacco, minibar, entertainment, fines, or personal).",
                       "Exclude non-reimbursable item")
            item.primary_outcome = item_outcome
            item.eligible_amount = item_elig
            item.excess_amount = item_excess
            item.non_reimbursable_amount = item_non_reimb
            total_eligible += item_elig
            total_excess += item_excess
            total_non_reimb += item_non_reimb
            overall_outcome = _pick_higher_precedence(overall_outcome, item_outcome)
            continue

        # 2. P2: Receipt Requirement & No-Receipt Monthly Cap
        p2 = policies.get("P2")
        if p2 and p2.is_active and not item.has_receipt:
            req_above = Decimal(str((p2.parameters_json or {}).get("receipt_required_above", 200)))
            monthly_cap = Decimal(str((p2.parameters_json or {}).get("no_receipt_monthly_cap", 1000)))
            if item_total > req_above:
                item_outcome = _pick_higher_precedence(item_outcome, "Needs Info")
                add_result(item.id, "P2", "Needs Info", item_total, Decimal("0"), Decimal("0"), Decimal("0"),
                           f"Receipt is required for expenses above ₹{req_above} (claimed ₹{item_total}).",
                           "Attach valid receipt")
                item_elig = Decimal("0.00")
            else:
                new_no_rec = running_no_receipt + item_total
                if new_no_rec > monthly_cap:
                    rem = max(Decimal("0.00"), monthly_cap - running_no_receipt)
                    exc = (item_total - rem).quantize(Decimal("0.01"))
                    item_outcome = _pick_higher_precedence(item_outcome, "Over Limit")
                    item_elig = min(item_elig, rem)
                    item_excess = max(item_excess, exc)
                    add_result(item.id, "P2", "Over Limit", item_total, rem, rem, exc,
                               f"Monthly no-receipt cap of ₹{monthly_cap} exceeded (prior ₹{running_no_receipt} + ₹{item_total} = ₹{new_no_rec}).",
                               "Provide receipt or cap at remaining allowance")
                running_no_receipt = new_no_rec

        # 3. Category-specific policies
        if item.category == "Hotel" and "P3" in policies and policies["P3"].is_active:
            p3 = policies["P3"]
            params = p3.parameters_json or {}
            per_night_limit = Decimal(str(params.get(f"tier_{item_tier}", 2500)))
            nights = (ext.num_nights if ext and ext.num_nights else None) or claim.trip_nights or 1
            allowed_base = (per_night_limit * nights).quantize(Decimal("0.01"))
            base_to_check = item_base if item_base > 0 else item_total

            # Mandatory GSTIN & Employee Name on Hotel Invoice
            missing_hotel = []
            if ext:
                if not ext.company_gstin:
                    missing_hotel.append("Company GSTIN")
                if not ext.employee_name:
                    missing_hotel.append("Employee Name")
            if missing_hotel:
                item_outcome = _pick_higher_precedence(item_outcome, "Needs Info")
                add_result(item.id, "P3", "Needs Info", item_total, allowed_base, item_elig, Decimal("0"),
                           f"Hotel invoice missing mandatory field(s): {', '.join(missing_hotel)}.",
                           f"Obtain updated invoice with {', '.join(missing_hotel)}")

            if base_to_check > allowed_base:
                exc = (base_to_check - allowed_base).quantize(Decimal("0.01"))
                elig = max(Decimal("0.00"), item_total - exc)
                item_outcome = _pick_higher_precedence(item_outcome, "Over Limit")
                item_elig = min(item_elig, elig)
                item_excess = max(item_excess, exc)
                add_result(item.id, "P3", "Over Limit", item_total, allowed_base, elig, exc,
                           f"Hotel room charge (₹{base_to_check} excl. GST for {nights} night(s)) exceeds Tier {item_tier} limit of ₹{per_night_limit}/night (allowed ₹{allowed_base}).",
                           "Cap reimbursement at policy limit")

        elif item.category == "Meals" and "P4" in policies and policies["P4"].is_active:
            p4 = policies["P4"]
            params = p4.parameters_json or {}
            daily_limit = Decimal(str(params.get(f"tier_{item_tier}", 600)))

            # Check hotel breakfast exclusion
            if item.is_breakfast and item_date and has_hotel_breakfast_on_date(db, claim.employee_id, item_date):
                item_outcome = _pick_higher_precedence(item_outcome, "Not Reimbursable")
                item_elig = Decimal("0.00")
                item_excess = Decimal("0.00")
                item_non_reimb = item_total
                add_result(item.id, "P4", "Not Reimbursable", item_total, Decimal("0"), Decimal("0"), Decimal("0"),
                           f"Separate breakfast claim (₹{item_total}) is not reimbursable because hotel accommodation on {item_date} includes breakfast.",
                           "Reject separate breakfast claim")
            else:
                prior_day = get_daily_category_total(db, claim.employee_id, item_date, "Meals", exclude_claim_id=claim.id)
                cur_day = running_meals_by_date.get(item_date, Decimal("0.00"))
                total_day = prior_day + cur_day + item_total
                running_meals_by_date[item_date] = cur_day + item_total
                if total_day > daily_limit:
                    rem = max(Decimal("0.00"), daily_limit - (prior_day + cur_day))
                    exc = (item_total - rem).quantize(Decimal("0.01"))
                    item_outcome = _pick_higher_precedence(item_outcome, "Over Limit")
                    item_elig = min(item_elig, rem)
                    item_excess = max(item_excess, exc)
                    add_result(item.id, "P4", "Over Limit", item_total, daily_limit, rem, exc,
                               f"Daily meal total ₹{total_day} (incl. GST) on {item_date} exceeds Tier {item_tier} cap of ₹{daily_limit}/day.",
                               "Cap daily meal reimbursement")

        elif item.category == "Client Meals" and "P5" in policies and policies["P5"].is_active:
            p5 = policies["P5"]
            per_head = Decimal(str((p5.parameters_json or {}).get("per_head_limit", 1500)))
            attendees = (ext.attendees if ext and ext.attendees else []) or []
            if not attendees:
                item_outcome = _pick_higher_precedence(item_outcome, "Needs Info")
                add_result(item.id, "P5", "Needs Info", item_total, per_head, item_elig, Decimal("0"),
                           "Client meal requires attendee names and business purpose.",
                           "Provide attendee list")
            else:
                allowed = (per_head * len(attendees)).quantize(Decimal("0.01"))
                if item_total > allowed:
                    exc = (item_total - allowed).quantize(Decimal("0.01"))
                    item_outcome = _pick_higher_precedence(item_outcome, "Over Limit")
                    item_elig = min(item_elig, allowed)
                    item_excess = max(item_excess, exc)
                    add_result(item.id, "P5", "Over Limit", item_total, allowed, allowed, exc,
                               f"Client meal ₹{item_total} for {len(attendees)} attendee(s) exceeds ₹{per_head}/head (allowed ₹{allowed}); written manager approval required.",
                               "Obtain written manager approval or cap at limit")

        elif item.category == "Local Travel" and "P6" in policies and policies["P6"].is_active:
            p6 = policies["P6"]
            daily_limit = Decimal(str((p6.parameters_json or {}).get("daily_limit", 1500)))
            prior_day = get_daily_category_total(db, claim.employee_id, item_date, "Local Travel", exclude_claim_id=claim.id)
            cur_day = running_travel_by_date.get(item_date, Decimal("0.00"))
            total_day = prior_day + cur_day + item_total
            running_travel_by_date[item_date] = cur_day + item_total
            if total_day > daily_limit:
                rem = max(Decimal("0.00"), daily_limit - (prior_day + cur_day))
                exc = (item_total - rem).quantize(Decimal("0.01"))
                item_outcome = _pick_higher_precedence(item_outcome, "Over Limit")
                item_elig = min(item_elig, rem)
                item_excess = max(item_excess, exc)
                add_result(item.id, "P6", "Over Limit", item_total, daily_limit, rem, exc,
                           f"Daily local travel total ₹{total_day} (incl. GST) on {item_date} exceeds ₹{daily_limit}/day cap.",
                           "Cap local travel at ₹1,500/day")

        elif item.category == "Intercity Travel" and "P7" in policies and policies["P7"].is_active:
            p7 = policies["P7"]
            preapproval_above = Decimal(str((p7.parameters_json or {}).get("flight_preapproval_above", 10000)))
            f_class = (ext.flight_class or "").lower() if ext else ""
            t_class = (ext.train_class or "").lower() if ext else ""
            prior_ref = ext.prior_approval_ref if ext else None

            if f_class and f_class not in ("economy", "economy class"):
                item_outcome = _pick_higher_precedence(item_outcome, "Not Reimbursable")
                item_elig = Decimal("0.00")
                item_non_reimb = item_total
                add_result(item.id, "P7", "Not Reimbursable", item_total, Decimal("0"), Decimal("0"), Decimal("0"),
                           f"Flight class '{ext.flight_class}' is not allowed; only Economy-class air travel is permitted.",
                           "Reject non-economy airfare")
            elif t_class and any(bad in t_class for bad in ["1st ac", "1ac", "first ac", "executive"]):
                item_outcome = _pick_higher_precedence(item_outcome, "Not Reimbursable")
                item_elig = Decimal("0.00")
                item_non_reimb = item_total
                add_result(item.id, "P7", "Not Reimbursable", item_total, Decimal("0"), Decimal("0"), Decimal("0"),
                           f"Train class '{ext.train_class}' exceeds maximum allowed 2nd AC.",
                           "Reject or cap at 2nd AC fare")
            elif ("flight" in desc_lower or f_class) and item_total > preapproval_above and not prior_ref:
                item_outcome = _pick_higher_precedence(item_outcome, "Needs Info")
                add_result(item.id, "P7", "Needs Info", item_total, item_total, item_elig, Decimal("0"),
                           f"Flight ticket ₹{item_total} exceeds ₹{preapproval_above} and requires a prior approval reference.",
                           "Provide prior approval reference")

        elif item.category == "Laundry" and "P8" in policies and policies["P8"].is_active:
            p8 = policies["P8"]
            min_nights = int((p8.parameters_json or {}).get("min_nights_exceeded", 3))
            daily_cap = Decimal(str((p8.parameters_json or {}).get("daily_limit", 400)))
            nights = claim.trip_nights or (ext.num_nights if ext else None)
            if nights is None:
                item_outcome = _pick_higher_precedence(item_outcome, "Needs Info")
                add_result(item.id, "P8", "Needs Info", item_total, daily_cap, item_elig, Decimal("0"),
                           "Trip duration (nights) is required to verify laundry eligibility (> 3 nights).",
                           "Specify trip nights")
            elif nights <= min_nights:
                item_outcome = _pick_higher_precedence(item_outcome, "Not Reimbursable")
                item_elig = Decimal("0.00")
                item_non_reimb = item_total
                add_result(item.id, "P8", "Not Reimbursable", item_total, Decimal("0"), Decimal("0"), Decimal("0"),
                           f"Laundry is only allowed for trips longer than {min_nights} nights (trip was {nights} nights).",
                           "Reject laundry claim")
            elif item_total > daily_cap:
                exc = (item_total - daily_cap).quantize(Decimal("0.01"))
                item_outcome = _pick_higher_precedence(item_outcome, "Over Limit")
                item_elig = min(item_elig, daily_cap)
                item_excess = max(item_excess, exc)
                add_result(item.id, "P8", "Over Limit", item_total, daily_cap, daily_cap, exc,
                           f"Laundry ₹{item_total} exceeds ₹{daily_cap}/day cap.",
                           "Cap laundry at ₹400/day")

        # 4. Evaluate custom dynamic policies (any active policy not in P1..P12)
        for pid, pol in policies.items():
            if pid in {f"P{i}" for i in range(1, 13)}:
                continue
            dyn_res = evaluate_custom_policy(pol, claim, item, monthly_emp_total_with_current)
            if dyn_res:
                d_out = dyn_res["outcome"]
                item_outcome = _pick_higher_precedence(item_outcome, d_out)
                if d_out == "Not Reimbursable":
                    item_elig = Decimal("0.00")
                    item_non_reimb = item_total
                elif d_out == "Over Limit":
                    item_elig = min(item_elig, dyn_res["eligible_amount"])
                    item_excess = max(item_excess, dyn_res["excess_amount"])
                add_result(
                    item.id,
                    pid,
                    d_out,
                    dyn_res["claimed_amount"],
                    dyn_res["allowed_amount"],
                    dyn_res["eligible_amount"],
                    dyn_res["excess_amount"],
                    dyn_res["explanation"],
                    dyn_res.get("required_action"),
                )

        # Unknown/generic expense categories are flagged for review rather than silently discarded
        if (item.category or "Other") not in {"Hotel", "Meals", "Client Meals", "Local Travel", "Intercity Travel", "Laundry", "Not Reimbursable"}:
            item_outcome = _pick_higher_precedence(item_outcome, "Needs Info")
            add_result(
                item.id,
                "CATEGORY_REVIEW",
                "Needs Info",
                item_total,
                item_total,
                item_elig,
                Decimal("0.00"),
                f"Expense category '{item.category or 'Unknown'}' is not a standard policy category and requires finance review.",
                "Confirm or assign expense category",
            )

        # If still Within Policy, record explicit Within Policy result
        if item_outcome == "Within Policy":
            add_result(
                item.id,
                "POLICY_OK",
                "Within Policy",
                item_total,
                item_total,
                item_total,
                Decimal("0.00"),
                f"'{item.description}' (₹{item_total}, {item.category}) complies with all active Meridian policies.",
                None,
            )

        item.primary_outcome = item_outcome
        item.eligible_amount = item_elig
        item.excess_amount = item_excess
        item.non_reimbursable_amount = item_non_reimb

        total_eligible += item_elig
        total_excess += item_excess
        total_non_reimb += item_non_reimb
        overall_outcome = _pick_higher_precedence(overall_outcome, item_outcome)

    if claim_level_needs_info:
        overall_outcome = _pick_higher_precedence(overall_outcome, "Needs Info")

    # P12: Approval thresholds
    p12 = policies.get("P12")
    fh_threshold = Decimal(str((p12.parameters_json or {}).get("finance_head_above", 25000))) if p12 else Decimal("25000")
    requires_manager = True
    requires_finance_head = monthly_emp_total_with_current > fh_threshold
    if requires_finance_head:
        add_result(
            None,
            "P12",
            "Needs Info",
            total_claimed,
            fh_threshold,
            total_eligible,
            Decimal("0.00"),
            f"Monthly employee total (₹{monthly_emp_total_with_current}) exceeds ₹{fh_threshold}; Finance Head approval required in addition to Manager approval.",
            "Obtain Manager and Finance Head approval",
        )

    audit_run.overall_outcome = overall_outcome
    audit_run.claimed_amount = total_claimed.quantize(Decimal("0.01"))
    audit_run.eligible_amount = total_eligible.quantize(Decimal("0.01"))
    audit_run.excess_amount = total_excess.quantize(Decimal("0.01"))
    audit_run.non_reimbursable_amount = total_non_reimb.quantize(Decimal("0.01"))
    audit_run.requires_manager_approval = requires_manager
    audit_run.requires_finance_head_approval = requires_finance_head

    claim.claimed_amount = audit_run.claimed_amount
    claim.eligible_amount = audit_run.eligible_amount
    claim.excess_amount = audit_run.excess_amount
    claim.non_reimbursable_amount = audit_run.non_reimbursable_amount
    claim.audit_status = overall_outcome

    # Ensure approval records exist
    emp = db.query(Employee).filter(Employee.employee_id == claim.employee_id).first()
    mgr_rec = db.query(ApprovalRecord).filter(
        ApprovalRecord.claim_id == claim.id, ApprovalRecord.approval_level == "manager"
    ).first()
    if not mgr_rec:
        mgr_emp = db.query(Employee).filter(Employee.employee_id == (emp.manager_id if emp else "E029")).first()
        db.add(ApprovalRecord(
            claim_id=claim.id,
            approval_level="manager",
            approver_id=mgr_emp.employee_id if mgr_emp else "E029",
            approver_name=mgr_emp.name if mgr_emp else "Shalini Gupta",
            status="Pending",
        ))
        claim.manager_approval_status = "Pending"

    fh_rec = db.query(ApprovalRecord).filter(
        ApprovalRecord.claim_id == claim.id, ApprovalRecord.approval_level == "finance_head"
    ).first()
    if requires_finance_head:
        if not fh_rec:
            fh_emp = db.query(Employee).filter(Employee.designation == "Finance Head").first()
            db.add(ApprovalRecord(
                claim_id=claim.id,
                approval_level="finance_head",
                approver_id=fh_emp.employee_id if fh_emp else "E028",
                approver_name=fh_emp.name if fh_emp else "Rahul Verghese",
                status="Pending",
            ))
        if claim.finance_head_approval_status == "Not Required":
            claim.finance_head_approval_status = "Pending"
    else:
        if not fh_rec:
            claim.finance_head_approval_status = "Not Required"

    db.add(AuditHistory(
        claim_id=claim.id,
        action="Audit Executed",
        actor=actor,
        details=f"Outcome: {overall_outcome} | Claimed ₹{audit_run.claimed_amount} | Eligible ₹{audit_run.eligible_amount}",
    ))
    db.commit()
    db.refresh(audit_run)
    return audit_run
