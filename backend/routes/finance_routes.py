from flask import Blueprint, g, jsonify, request
from database import SessionLocal
from middleware.auth import require_role
from models import Claim
from routes.serializers import serialize_claim
from schemas.audit_schema import (
    FinanceApproveSchema,
    FinanceNoteSchema,
    FinanceRejectSchema,
    FinanceRequestInfoSchema,
)
from services.approval_service import (
    add_internal_note,
    process_approval,
    process_rejection,
    process_request_info,
)
from services.auth_service import ROLE_FINANCE

finance_bp = Blueprint("finance", __name__, url_prefix="/api/claims")


@finance_bp.route("/<int:claim_id>/approve", methods=["POST"])
@require_role(ROLE_FINANCE)
def approve_claim(claim_id: int):
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        payload = FinanceApproveSchema.model_validate(request.get_json(silent=True) or {})
        reviewer = getattr(g, "current_user_name", None) or payload.reviewer
        updated = process_approval(
            db,
            claim,
            reviewer=reviewer,
            approval_level=payload.approval_level,
            approver_name=payload.approver_name or reviewer,
            reference_code=payload.reference_code,
            notes=payload.notes,
        )
        return jsonify({"claim": serialize_claim(updated, include_details=True)})
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@finance_bp.route("/<int:claim_id>/reject", methods=["POST"])
@require_role(ROLE_FINANCE)
def reject_claim(claim_id: int):
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        payload = FinanceRejectSchema.model_validate(request.get_json(force=True) or {})
        reviewer = getattr(g, "current_user_name", None) or payload.reviewer
        updated = process_rejection(db, claim, reviewer=reviewer, reason=payload.reason, notes=payload.notes)
        return jsonify({"claim": serialize_claim(updated, include_details=True)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@finance_bp.route("/<int:claim_id>/request-info", methods=["POST"])
@require_role(ROLE_FINANCE)
def request_info(claim_id: int):
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        payload = FinanceRequestInfoSchema.model_validate(request.get_json(force=True) or {})
        reviewer = getattr(g, "current_user_name", None) or payload.reviewer
        updated = process_request_info(db, claim, reviewer=reviewer, message=payload.message)
        return jsonify({"claim": serialize_claim(updated, include_details=True)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@finance_bp.route("/<int:claim_id>/notes", methods=["POST"])
@require_role(ROLE_FINANCE)
def add_note(claim_id: int):
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        payload = FinanceNoteSchema.model_validate(request.get_json(force=True) or {})
        reviewer = getattr(g, "current_user_name", None) or payload.reviewer
        updated = add_internal_note(db, claim, reviewer=reviewer, note=payload.note)
        return jsonify({"claim": serialize_claim(updated, include_details=True)})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()
