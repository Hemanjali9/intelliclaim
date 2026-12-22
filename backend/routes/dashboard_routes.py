from collections import defaultdict
from decimal import Decimal
from flask import Blueprint, jsonify
from sqlalchemy.orm import joinedload, selectinload

from database import SessionLocal
from middleware.auth import require_role
from models import AuditResult, AuditRun, Claim, DuplicateMatch
from routes.serializers import serialize_claim
from services.auth_service import ROLE_FINANCE

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.route("/summary", methods=["GET"])
@require_role(ROLE_FINANCE)
def get_summary():
    db = SessionLocal()
    try:
        claims = db.query(Claim).all()
        total_claims = len(claims)
        pending = sum(1 for c in claims if c.final_decision == "Pending")
        under_review = sum(1 for c in claims if (getattr(c, "status", "") or "").upper() == "UNDER_REVIEW")
        needs_info = sum(1 for c in claims if c.final_decision == "Info Requested" or (getattr(c, "status", "") or "").upper() == "NEEDS_INFORMATION")
        approved = sum(1 for c in claims if c.final_decision == "Approved")
        rejected = sum(1 for c in claims if c.final_decision == "Rejected")
        flagged = sum(
            1
            for c in claims
            if c.audit_status in ("Over Limit", "Needs Info", "Possible Duplicate", "Not Reimbursable")
        )
        total_claimed = sum((Decimal(str(c.claimed_amount or 0)) for c in claims), Decimal("0.00"))
        total_eligible = sum((Decimal(str(c.eligible_amount or 0)) for c in claims), Decimal("0.00"))
        total_excess = sum((Decimal(str(c.excess_amount or 0)) for c in claims), Decimal("0.00"))
        total_approved = sum(
            (Decimal(str(c.eligible_amount or 0)) for c in claims if c.final_decision == "Approved"),
            Decimal("0.00"),
        )
        duplicate_count = db.query(DuplicateMatch).count()

        return jsonify({
            "total_claims": total_claims,
            "pending_claims": pending,
            "under_review_claims": under_review,
            "needs_info_claims": needs_info,
            "approved_claims": approved,
            "rejected_claims": rejected,
            "flagged_claims": flagged,
            "duplicate_count": duplicate_count,
            "total_claimed_amount": float(total_claimed),
            "total_eligible_amount": float(total_eligible),
            "total_excess_amount": float(total_excess),
            "total_approved_amount": float(total_approved),
        })
    finally:
        db.close()


@dashboard_bp.route("/charts", methods=["GET"])
@require_role(ROLE_FINANCE)
def get_charts():
    db = SessionLocal()
    try:
        claims = db.query(Claim).all()

        # Monthly Trend & Claimed vs Approved
        monthly = defaultdict(lambda: {"month": "", "claimed": 0.0, "eligible": 0.0, "approved": 0.0})
        category_dist = defaultdict(lambda: {"category": "", "amount": 0.0, "count": 0})

        for c in claims:
            dt = c.expense_date or c.submission_date
            m_key = dt.strftime("%Y-%m") if dt else "Unknown"
            monthly[m_key]["month"] = m_key
            monthly[m_key]["claimed"] += float(c.claimed_amount or 0)
            monthly[m_key]["eligible"] += float(c.eligible_amount or 0)
            if c.final_decision == "Approved":
                monthly[m_key]["approved"] += float(c.eligible_amount or 0)

            cat = c.category or "Other"
            category_dist[cat]["category"] = cat
            category_dist[cat]["amount"] += float(c.claimed_amount or 0)
            category_dist[cat]["count"] += 1

        # Violation distribution from latest audit runs only
        violation_counts = defaultdict(int)
        results = (
            db.query(AuditResult)
            .join(AuditRun, AuditResult.audit_run_id == AuditRun.id)
            .filter(AuditRun.is_latest.is_(True), AuditResult.outcome != "Within Policy")
            .all()
        )
        for r in results:
            violation_counts[r.outcome] += 1

        return jsonify({
            "monthly_trend": sorted(monthly.values(), key=lambda x: x["month"]),
            "category_distribution": list(category_dist.values()),
            "violation_distribution": [
                {"outcome": k, "count": v} for k, v in violation_counts.items()
            ],
        })
    finally:
        db.close()


@dashboard_bp.route("/duplicates", methods=["GET"])
@require_role(ROLE_FINANCE)
def get_duplicate_alerts():
    db = SessionLocal()
    try:
        matches = db.query(DuplicateMatch).order_by(DuplicateMatch.created_at.desc()).limit(100).all()
        rows = []
        for m in matches:
            c = db.query(Claim).filter(Claim.id == m.claim_id).first()
            mc = db.query(Claim).filter(Claim.id == m.matching_claim_id).first() if m.matching_claim_id else None
            rows.append({
                "id": m.id,
                "claim_id": m.claim_id,
                "claim_code": c.claim_code if c else None,
                "employee_id": c.employee_id if c else None,
                "matching_claim_id": m.matching_claim_id,
                "matching_claim_code": mc.claim_code if mc else None,
                "vendor_name": m.vendor_name,
                "bill_number": m.bill_number,
                "receipt_date": str(m.receipt_date) if m.receipt_date else None,
                "amount": float(m.amount) if m.amount is not None else None,
                "match_reason": m.match_reason,
                "similarity_score": m.similarity_score,
                "resolved": m.resolved,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            })
        return jsonify({"duplicates": rows})
    finally:
        db.close()


@dashboard_bp.route("/recent-claims", methods=["GET"])
@require_role(ROLE_FINANCE)
def get_recent_claims():
    db = SessionLocal()
    try:
        claims = (
            db.query(Claim)
            .options(joinedload(Claim.employee), selectinload(Claim.receipts))
            .order_by(Claim.created_at.desc())
            .limit(10)
            .all()
        )
        return jsonify({"claims": [serialize_claim(c) for c in claims]})
    finally:
        db.close()
