from collections import defaultdict
from decimal import Decimal
from flask import Blueprint, g, jsonify
from sqlalchemy.orm import joinedload, selectinload

from database import SessionLocal
from middleware.auth import require_auth
from models import Claim, Notification
from routes.serializers import serialize_claim
from services.notification_service import serialize_notification

employee_bp = Blueprint("employee", __name__, url_prefix="/api/employee")


@employee_bp.route("/dashboard", methods=["GET"])
@require_auth
def employee_dashboard():
    emp_id = getattr(g, "current_employee_id", None)
    db = SessionLocal()
    try:
        if not emp_id:
            return jsonify({
                "summary": {
                    "total_claims": 0, "draft_claims": 0, "submitted_claims": 0,
                    "pending_review": 0, "approved_claims": 0, "rejected_claims": 0,
                    "needs_information": 0, "total_claimed_amount": 0.0, "total_approved_amount": 0.0,
                },
                "monthly_trend": [],
                "status_overview": [],
                "recent_claims": [],
                "notifications": [],
                "pending_actions": [],
            })

        claims = (
            db.query(Claim)
            .options(joinedload(Claim.employee), selectinload(Claim.receipts))
            .filter(Claim.employee_id == emp_id)
            .order_by(Claim.created_at.desc())
            .all()
        )

        total_claims = len(claims)
        draft_claims = sum(1 for c in claims if (c.status or "").upper() in ("DRAFT", "READY_FOR_REVIEW", "EXTRACTION_FAILED"))
        submitted_claims = sum(1 for c in claims if (c.status or "").upper() == "SUBMITTED")
        pending_review = sum(1 for c in claims if c.final_decision == "Pending" and (c.status or "").upper() not in ("DRAFT", "APPROVED", "REJECTED"))
        approved_claims = sum(1 for c in claims if c.final_decision == "Approved" or (c.status or "").upper() == "APPROVED")
        rejected_claims = sum(1 for c in claims if c.final_decision == "Rejected" or (c.status or "").upper() == "REJECTED")
        needs_info = sum(1 for c in claims if c.final_decision == "Info Requested" or (c.status or "").upper() == "NEEDS_INFORMATION")

        total_claimed = sum((Decimal(str(c.claimed_amount or 0)) for c in claims), Decimal("0.00"))
        total_approved = sum(
            (Decimal(str(c.eligible_amount or 0)) for c in claims if c.final_decision == "Approved"),
            Decimal("0.00"),
        )

        monthly = defaultdict(lambda: {"month": "", "claimed": 0.0, "approved": 0.0})
        for c in claims:
            dt = c.expense_date or c.submission_date
            mk = dt.strftime("%Y-%m") if dt else "Unknown"
            monthly[mk]["month"] = mk
            monthly[mk]["claimed"] += float(c.claimed_amount or 0)
            if c.final_decision == "Approved":
                monthly[mk]["approved"] += float(c.eligible_amount or 0)

        status_overview = [
            {"status": "Approved", "count": approved_claims},
            {"status": "Pending Review", "count": pending_review},
            {"status": "Needs Info", "count": needs_info},
            {"status": "Rejected", "count": rejected_claims},
            {"status": "Draft", "count": draft_claims},
        ]

        notifs = (
            db.query(Notification)
            .filter(Notification.user_id == g.current_user_id)
            .order_by(Notification.created_at.desc())
            .limit(6)
            .all()
        )

        pending_actions = [
            {
                "claim_id": c.id,
                "claim_code": c.claim_code,
                "type": "needs_information" if (c.final_decision == "Info Requested" or c.status == "NEEDS_INFORMATION") else "draft",
                "title": f"Response needed on {c.claim_code}" if (c.final_decision == "Info Requested" or c.status == "NEEDS_INFORMATION") else f"Complete draft {c.claim_code}",
                "amount": float(c.claimed_amount or 0),
            }
            for c in claims
            if c.final_decision == "Info Requested" or (c.status or "").upper() in ("NEEDS_INFORMATION", "DRAFT", "EXTRACTION_FAILED")
        ]

        return jsonify({
            "summary": {
                "total_claims": total_claims,
                "draft_claims": draft_claims,
                "submitted_claims": submitted_claims,
                "pending_review": pending_review,
                "approved_claims": approved_claims,
                "rejected_claims": rejected_claims,
                "needs_information": needs_info,
                "total_claimed_amount": float(total_claimed),
                "total_approved_amount": float(total_approved),
            },
            "monthly_trend": sorted(monthly.values(), key=lambda x: x["month"]),
            "status_overview": [s for s in status_overview if s["count"] > 0],
            "recent_claims": [serialize_claim(c) for c in claims[:6]],
            "notifications": [serialize_notification(n) for n in notifs],
            "pending_actions": pending_actions[:5],
        })
    finally:
        db.close()


@employee_bp.route("/claims", methods=["GET"])
@require_auth
def employee_claims():
    emp_id = getattr(g, "current_employee_id", None)
    if not emp_id:
        return jsonify({"claims": []})
    db = SessionLocal()
    try:
        claims = (
            db.query(Claim)
            .options(joinedload(Claim.employee), selectinload(Claim.receipts))
            .filter(Claim.employee_id == emp_id)
            .order_by(Claim.created_at.desc())
            .all()
        )
        return jsonify({"claims": [serialize_claim(c) for c in claims]})
    finally:
        db.close()
