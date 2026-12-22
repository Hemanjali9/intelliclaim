from flask import Blueprint, jsonify
from database import SessionLocal
from middleware.auth import can_access_claim, require_auth, require_role
from models import Claim
from routes.serializers import serialize_claim
from services.auth_service import ROLE_FINANCE
from services.policy_engine import run_claim_audit

audit_bp = Blueprint("audit", __name__, url_prefix="/api/claims")


@audit_bp.route("/<int:claim_id>/audit", methods=["POST"])
@require_role(ROLE_FINANCE)
def audit_claim(claim_id: int):
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        run_claim_audit(db, claim, actor="Finance Executive")
        db.refresh(claim)
        return jsonify({"claim": serialize_claim(claim, include_details=True)})
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to execute audit for this claim."}), 500
    finally:
        db.close()


@audit_bp.route("/<int:claim_id>/re-audit", methods=["POST"])
@require_role(ROLE_FINANCE)
def re_audit_claim(claim_id: int):
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        run_claim_audit(db, claim, actor="Re-Audit")
        db.refresh(claim)
        return jsonify({"claim": serialize_claim(claim, include_details=True)})
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to re-audit this claim."}), 500
    finally:
        db.close()


@audit_bp.route("/<int:claim_id>/audit-results", methods=["GET"])
@require_auth
def get_audit_results(claim_id: int):
    db = SessionLocal()
    try:
        claim = db.query(Claim).filter(Claim.id == claim_id).first()
        if not claim:
            return jsonify({"error": "Claim not found."}), 404
        if not can_access_claim(claim):
            return jsonify({"error": "Access denied."}), 403
        serialized = serialize_claim(claim, include_details=True)
        return jsonify({
            "claim_id": claim.id,
            "claim_code": claim.claim_code,
            "latest_audit_run": serialized.get("latest_audit_run"),
            "duplicate_matches": serialized.get("duplicate_matches", []),
        })
    finally:
        db.close()
