from datetime import date
from decimal import Decimal
from flask import Blueprint, g, jsonify, request
from sqlalchemy import or_
from sqlalchemy.orm import joinedload, selectinload

from config import Config
from database import SessionLocal
from middleware.auth import can_access_claim, is_finance_user, require_auth
from models import AuditHistory, Claim, ClaimComment, DuplicateMatch, Employee, ExpenseLineItem, Receipt, TripProject
from routes.serializers import serialize_claim
from schemas.claim_schema import ClaimCreateSchema, ClaimUpdateSchema
from services.notification_service import notify_finance_executives
from services.policy_engine import resolve_city_tier, run_claim_audit

claim_bp = Blueprint("claims", __name__, url_prefix="/api/claims")

ALLOWED_SORT_COLUMNS = {
    "id": Claim.id,
    "claim_code": Claim.claim_code,
    "submission_date": Claim.submission_date,
    "expense_date": Claim.expense_date,
    "city": Claim.city,
    "category": Claim.category,
    "claimed_amount": Claim.claimed_amount,
    "eligible_amount": Claim.eligible_amount,
    "audit_status": Claim.audit_status,
    "final_decision": Claim.final_decision,
    "created_at": Claim.created_at,
    "updated_at": Claim.updated_at,
}


def _generate_claim_code(db) -> str:
    count = db.query(Claim).count() + 1
    return f"CLM-2026-{count:04d}"


@claim_bp.route("", methods=["GET"])
@require_auth
def list_claims():
    db = SessionLocal()
    try:
        query = db.query(Claim).options(joinedload(Claim.employee), selectinload(Claim.receipts))
        # Enforce strict employee data isolation on backend
        if not is_finance_user():
            query = query.filter(Claim.employee_id == getattr(g, "current_employee_id", ""))
        search = request.args.get("search", "").strip()
        employee_id = request.args.get("employee_id", "").strip()
        category = request.args.get("category", "").strip()
        status = request.args.get("status", "").strip()
        date_from = request.args.get("date_from", "").strip()
        date_to = request.args.get("date_to", "").strip()
        sort_by = request.args.get("sort_by", "created_at").strip()
        sort_dir = request.args.get("sort_dir", "desc").strip().lower()

        try:
            page = max(1, int(request.args.get("page", 1)))
        except (TypeError, ValueError):
            return jsonify({"error": "Invalid 'page' parameter. Must be a positive integer."}), 400

        try:
            per_page = min(100, max(1, int(request.args.get("per_page", 20))))
        except (TypeError, ValueError):
            return jsonify({"error": "Invalid 'per_page' parameter. Must be a positive integer."}), 400

        if search:
            query = query.join(Employee, Claim.employee_id == Employee.employee_id).filter(
                or_(
                    Claim.claim_code.ilike(f"%{search}%"),
                    Employee.name.ilike(f"%{search}%"),
                    Claim.city.ilike(f"%{search}%"),
                    Claim.business_purpose.ilike(f"%{search}%"),
                    Claim.trip_project_code.ilike(f"%{search}%"),
                )
            )
        if employee_id:
            query = query.filter(Claim.employee_id == employee_id)
        if category:
            query = query.filter(Claim.category == category)
        if status:
            query = query.filter(or_(Claim.audit_status == status, Claim.final_decision == status))
        if date_from:
            try:
                query = query.filter(Claim.expense_date >= date.fromisoformat(date_from))
            except ValueError:
                return jsonify({"error": f"Invalid 'date_from' format: '{date_from}'. Use YYYY-MM-DD."}), 400
        if date_to:
            try:
                query = query.filter(Claim.expense_date <= date.fromisoformat(date_to))
            except ValueError:
                return jsonify({"error": f"Invalid 'date_to' format: '{date_to}'. Use YYYY-MM-DD."}), 400

        sort_col = ALLOWED_SORT_COLUMNS.get(sort_by, Claim.created_at)
        query = query.order_by(sort_col.asc() if sort_dir == "asc" else sort_col.desc())

        total = query.count()
        items = query.offset((page - 1) * per_page).limit(per_page).all()

        return jsonify({
            "claims": [serialize_claim(c) for c in items],
            "total": total,
            "page": page,
            "per_page": per_page,
            "pages": max(1, (total + per_page - 1) // per_page),
        })
    finally:
        db.close()


@claim_bp.route("/employees", methods=["GET"])
@require_auth
def list_employees():
    db = SessionLocal()
    try:
        if is_finance_user():
            emps = db.query(Employee).order_by(Employee.employee_id.asc()).all()
            trips = db.query(TripProject).order_by(TripProject.code.asc()).all()
        else:
            emp_id = getattr(g, "current_employee_id", "")
            emps = db.query(Employee).filter(Employee.employee_id == emp_id).all()
            trips = db.query(TripProject).order_by(TripProject.code.asc()).all()
        return jsonify({
            "employees": [
                {
                    "employee_id": e.employee_id,
                    "name": e.name,
                    "email": e.email,
                    "department": e.department,
                    "designation": e.designation,
                    "base_city": e.base_city,
                    "manager_id": e.manager_id,
                }
                for e in emps
            ],
            "trips_projects": [
                {
                    "code": t.code,
                    "type": t.type,
                    "name": t.name,
                    "city": t.city,
                    "start_date": str(t.start_date),
                    "end_date": str(t.end_date),
                    "employee_id": t.employee_id,
                }
                for t in trips
            ],
        })
    finally:
        db.close()


@claim_bp.route("", methods=["POST"])
@require_auth
def create_claim():
    db = SessionLocal()
    try:
        payload = ClaimCreateSchema.model_validate(request.get_json(force=True) or {})
        # Employees may only create claims for their own profile (prevent spoofing)
        effective_emp_id = payload.employee_id if is_finance_user() else (getattr(g, "current_employee_id", None) or payload.employee_id)
        emp = db.query(Employee).filter(Employee.employee_id == effective_emp_id).first()
        if not emp:
            return jsonify({"error": f"Employee {effective_emp_id} not found."}), 404

        sub_date = date.fromisoformat(payload.submission_date) if payload.submission_date else date.fromisoformat(Config.REFERENCE_DATE)
        exp_date = date.fromisoformat(payload.expense_date) if payload.expense_date else None
        norm_city, tier = resolve_city_tier(payload.city)

        claim = Claim(
            claim_code=_generate_claim_code(db),
            employee_id=effective_emp_id,
            submission_date=sub_date,
            expense_date=exp_date,
            city=norm_city or payload.city,
            city_tier=tier,
            category=payload.category or "Other",
            trip_project_code=payload.trip_project_code,
            business_purpose=payload.business_purpose,
            employee_note=payload.employee_note,
            trip_nights=payload.trip_nights,
            claimed_amount=payload.claimed_amount or Decimal("0.00"),
            status="SUBMITTED",
            is_synthetic=payload.is_synthetic,
        )
        db.add(claim)
        db.flush()

        # Attach receipts
        if payload.receipt_ids:
            receipts = db.query(Receipt).filter(Receipt.id.in_(payload.receipt_ids)).all()
            for r in receipts:
                r.claim_id = claim.id

        # Create line items
        total_amt = Decimal("0.00")
        for li in payload.line_items:
            li_date = date.fromisoformat(li.expense_date) if li.expense_date else exp_date
            item = ExpenseLineItem(
                claim_id=claim.id,
                receipt_id=li.receipt_id,
                description=li.description,
                category=li.category,
                quantity=li.quantity,
                unit_price=li.unit_price or li.total_amount,
                amount_before_gst=li.amount_before_gst or (li.total_amount - (li.gst_amount or Decimal("0.00"))),
                gst_amount=li.gst_amount or Decimal("0.00"),
                total_amount=li.total_amount,
                expense_date=li_date,
                city=li.city or norm_city,
                is_breakfast=li.is_breakfast,
                is_prohibited=li.is_prohibited,
                has_receipt=li.has_receipt,
            )
            db.add(item)
            total_amt += li.total_amount

        if payload.line_items:
            claim.claimed_amount = total_amt.quantize(Decimal("0.01"))

        db.add(AuditHistory(
            claim_id=claim.id,
            action="Claim Created",
            actor=emp.name,
            actor_id=getattr(g, "current_user_id", None),
            actor_role=getattr(g, "current_user_role", None),
            new_status="SUBMITTED",
            details=f"Claim {claim.claim_code} created.",
        ))
        db.commit()

        # Run initial deterministic policy audit immediately
        run_claim_audit(db, claim, actor="Auto-Audit")
        db.refresh(claim)

        # Notify finance executives of new claim submission
        notify_finance_executives(
            db,
            f"New Claim Submitted — {claim.claim_code}",
            f"{emp.name} submitted {claim.claim_code} for ₹{float(claim.claimed_amount or 0):,.2f} ({claim.category}).",
            notification_type="info",
            related_claim_id=claim.id,
        )
        if db.query(DuplicateMatch).filter(DuplicateMatch.claim_id == claim.id).count() > 0:
            notify_finance_executives(
                db,
                f"Duplicate Alert — {claim.claim_code}",
                f"Possible duplicate receipt detected on claim {claim.claim_code} ({emp.name}).",
                notification_type="warning",
                related_claim_id=claim.id,
            )
        db.commit()
        return jsonify({"claim": serialize_claim(claim, include_details=True)}), 201
    except Exception as exc:
        db.rollback()
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@claim_bp.route("/<int:claim_id>", methods=["GET"])
@require_auth
def get_claim(claim_id: int):
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        if not can_access_claim(claim):
            return jsonify({"error": "Access denied."}), 403
        return jsonify({"claim": serialize_claim(claim, include_details=True)})
    finally:
        db.close()


@claim_bp.route("/<int:claim_id>", methods=["PUT"])
@require_auth
def update_claim(claim_id: int):
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        if not can_access_claim(claim):
            return jsonify({"error": "Access denied."}), 403
        if not is_finance_user() and claim.final_decision in ("Approved", "Rejected"):
            return jsonify({"error": "Cannot modify a claim that has already been decided."}), 403

        payload = ClaimUpdateSchema.model_validate(request.get_json(force=True) or {})
        if payload.expense_date is not None:
            claim.expense_date = date.fromisoformat(payload.expense_date) if payload.expense_date else None
        if payload.city is not None:
            norm_city, tier = resolve_city_tier(payload.city)
            claim.city = norm_city or payload.city
            claim.city_tier = tier
        if payload.category is not None:
            claim.category = payload.category
        if payload.trip_project_code is not None:
            claim.trip_project_code = payload.trip_project_code
        if payload.business_purpose is not None:
            claim.business_purpose = payload.business_purpose
        if payload.employee_note is not None:
            claim.employee_note = payload.employee_note
        if payload.trip_nights is not None:
            claim.trip_nights = payload.trip_nights
        if payload.claimed_amount is not None:
            claim.claimed_amount = payload.claimed_amount

        if payload.line_items is not None:
            db.query(ExpenseLineItem).filter(ExpenseLineItem.claim_id == claim.id).delete()
            total_amt = Decimal("0.00")
            for li in payload.line_items:
                li_date = date.fromisoformat(li.expense_date) if li.expense_date else claim.expense_date
                db.add(ExpenseLineItem(
                    claim_id=claim.id,
                    receipt_id=li.receipt_id,
                    description=li.description,
                    category=li.category,
                    quantity=li.quantity,
                    unit_price=li.unit_price or li.total_amount,
                    amount_before_gst=li.amount_before_gst or (li.total_amount - (li.gst_amount or Decimal("0.00"))),
                    gst_amount=li.gst_amount or Decimal("0.00"),
                    total_amount=li.total_amount,
                    expense_date=li_date,
                    city=li.city or claim.city,
                    is_breakfast=li.is_breakfast,
                    is_prohibited=li.is_prohibited,
                    has_receipt=li.has_receipt,
                ))
                total_amt += li.total_amount
            claim.claimed_amount = total_amt.quantize(Decimal("0.01"))

        db.add(AuditHistory(claim_id=claim.id, action="Claim Updated", actor="Finance Executive", details="Claim details updated."))
        db.commit()
        run_claim_audit(db, claim, actor="Re-Audit")
        db.refresh(claim)
        return jsonify({"claim": serialize_claim(claim, include_details=True)})
    except Exception as exc:
        db.rollback()
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@claim_bp.route("/<int:claim_id>", methods=["DELETE"])
@require_auth
def delete_claim(claim_id: int):
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        if not can_access_claim(claim):
            return jsonify({"error": "Access denied."}), 403
        if not is_finance_user() and claim.final_decision in ("Approved", "Rejected"):
            return jsonify({"error": "Cannot delete a decided claim."}), 403
        db.delete(claim)
        db.commit()
        return jsonify({"message": "Claim deleted."})
    except Exception as exc:
        db.rollback()
        return jsonify({"error": f"Failed to delete claim: {exc}"}), 500
    finally:
        db.close()


@claim_bp.route("/<int:claim_id>/respond", methods=["POST"])
@require_auth
def respond_to_info_request(claim_id: int):
    """Allow employee to respond to a NEEDS_INFORMATION request and return claim to review."""
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        if not can_access_claim(claim):
            return jsonify({"error": "Access denied."}), 403
        data = request.get_json(silent=True) or {}
        message = str(data.get("message") or "").strip()
        if not message:
            return jsonify({"error": "Response message is required."}), 400

        prev_status = claim.status
        claim.status = "UNDER_REVIEW"
        claim.final_decision = "Pending"
        db.add(ClaimComment(
            claim_id=claim.id,
            user_id=getattr(g, "current_user_id", None),
            author_name=getattr(g, "current_user_name", "Employee"),
            author_role=getattr(g, "current_user_role", "EMPLOYEE"),
            comment=message,
            is_internal=False,
        ))
        db.add(AuditHistory(
            claim_id=claim.id,
            action="Employee Response Submitted",
            actor=getattr(g, "current_user_name", "Employee"),
            actor_id=getattr(g, "current_user_id", None),
            actor_role=getattr(g, "current_user_role", None),
            previous_status=prev_status,
            new_status="UNDER_REVIEW",
            details=message,
        ))
        notify_finance_executives(
            db,
            f"Employee Responded — {claim.claim_code}",
            f"{getattr(g, 'current_user_name', 'Employee')} responded to your info request on {claim.claim_code}: {message}",
            notification_type="info",
            related_claim_id=claim.id,
        )
        db.commit()
        db.refresh(claim)
        return jsonify({"claim": serialize_claim(claim, include_details=True)})
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to submit response."}), 500
    finally:
        db.close()
