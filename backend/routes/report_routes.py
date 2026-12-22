from collections import defaultdict
from flask import Blueprint, Response, jsonify
from sqlalchemy.orm import joinedload
from database import SessionLocal
from middleware.auth import require_role
from models import AuditResult, AuditRun, Claim
from services.auth_service import ROLE_FINANCE
from services.report_generator import generate_claims_csv, generate_claims_pdf

report_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@report_bp.route("", methods=["GET"])
@require_role(ROLE_FINANCE)
def reports_overview():
    db = SessionLocal()
    try:
        claims = db.query(Claim).all()
        return jsonify({
            "total_claims": len(claims),
            "total_claimed_amount": round(sum(float(c.claimed_amount or 0) for c in claims), 2),
            "total_eligible_amount": round(sum(float(c.eligible_amount or 0) for c in claims), 2),
            "endpoints": {
                "employees": "/api/reports/employees",
                "categories": "/api/reports/categories",
                "violations": "/api/reports/violations",
                "export_csv": "/api/reports/export/csv",
                "export_pdf": "/api/reports/export/pdf",
            },
        })
    finally:
        db.close()


@report_bp.route("/employees", methods=["GET"])
@require_role(ROLE_FINANCE)
def employee_report():
    db = SessionLocal()
    try:
        claims = db.query(Claim).options(joinedload(Claim.employee)).all()
        by_emp = defaultdict(lambda: {
            "employee_id": "",
            "employee_name": "",
            "department": "",
            "claim_count": 0,
            "claimed_amount": 0.0,
            "eligible_amount": 0.0,
            "excess_amount": 0.0,
            "non_reimbursable_amount": 0.0,
            "approved_count": 0,
        })
        for c in claims:
            row = by_emp[c.employee_id]
            row["employee_id"] = c.employee_id
            row["employee_name"] = c.employee.name if c.employee else c.employee_id
            row["department"] = c.employee.department if c.employee else ""
            row["claim_count"] += 1
            row["claimed_amount"] += float(c.claimed_amount or 0)
            row["eligible_amount"] += float(c.eligible_amount or 0)
            row["excess_amount"] += float(c.excess_amount or 0)
            row["non_reimbursable_amount"] += float(c.non_reimbursable_amount or 0)
            if c.final_decision == "Approved":
                row["approved_count"] += 1

        return jsonify({"employees": sorted(by_emp.values(), key=lambda x: x["claimed_amount"], reverse=True)})
    finally:
        db.close()


@report_bp.route("/categories", methods=["GET"])
@require_role(ROLE_FINANCE)
def category_report():
    db = SessionLocal()
    try:
        claims = db.query(Claim).all()
        by_cat = defaultdict(lambda: {"category": "", "claim_count": 0, "claimed_amount": 0.0, "eligible_amount": 0.0})
        for c in claims:
            cat = c.category or "Other"
            row = by_cat[cat]
            row["category"] = cat
            row["claim_count"] += 1
            row["claimed_amount"] += float(c.claimed_amount or 0)
            row["eligible_amount"] += float(c.eligible_amount or 0)
        return jsonify({"categories": list(by_cat.values())})
    finally:
        db.close()


@report_bp.route("/violations", methods=["GET"])
@require_role(ROLE_FINANCE)
def violations_report():
    db = SessionLocal()
    try:
        results = (
            db.query(AuditResult)
            .join(AuditRun, AuditResult.audit_run_id == AuditRun.id)
            .filter(AuditRun.is_latest.is_(True), AuditResult.outcome != "Within Policy")
            .order_by(AuditResult.created_at.desc())
            .all()
        )
        by_pol = defaultdict(lambda: {"policy_id": "", "outcome": "", "count": 0, "total_excess": 0.0})
        for r in results:
            key = (r.policy_id, r.outcome)
            row = by_pol[key]
            row["policy_id"] = r.policy_id
            row["outcome"] = r.outcome
            row["count"] += 1
            row["total_excess"] += float(r.excess_amount or 0)
        return jsonify({"violations": list(by_pol.values())})
    finally:
        db.close()


@report_bp.route("/export/csv", methods=["GET"])
@require_role(ROLE_FINANCE)
def export_csv():
    db = SessionLocal()
    try:
        csv_data = generate_claims_csv(db)
        return Response(
            csv_data,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment; filename=expense_claims_report.csv"},
        )
    finally:
        db.close()


@report_bp.route("/export/pdf", methods=["GET"])
@require_role(ROLE_FINANCE)
def export_pdf():
    db = SessionLocal()
    try:
        pdf_bytes = generate_claims_pdf(db)
        return Response(
            pdf_bytes,
            mimetype="application/pdf",
            headers={"Content-Disposition": "attachment; filename=expense_claims_report.pdf"},
        )
    finally:
        db.close()
