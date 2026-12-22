import json
from datetime import date
from flask import Blueprint, jsonify, request

from config import Config
from database import SessionLocal
from middleware.auth import require_auth, require_role
from models import Claim, Policy, PolicyVersion
from routes.serializers import serialize_policy
from schemas.policy_schema import ALLOWED_RULE_TYPES, PolicyCreateSchema, PolicyUpdateSchema
from services.auth_service import ROLE_FINANCE
from services.policy_engine import run_claim_audit

policy_bp = Blueprint("policies", __name__, url_prefix="/api/policies")


@policy_bp.route("", methods=["GET"])
@require_auth
def list_policies():
    db = SessionLocal()
    try:
        policies = db.query(Policy).order_by(Policy.id.asc()).all()
        return jsonify({"policies": [serialize_policy(p) for p in policies]})
    finally:
        db.close()


@policy_bp.route("", methods=["POST"])
@require_role(ROLE_FINANCE)
def create_policy():
    db = SessionLocal()
    try:
        payload = PolicyCreateSchema.model_validate(request.get_json(force=True) or {})
        if payload.rule_type not in ALLOWED_RULE_TYPES:
            return jsonify({"error": f"Unsupported rule_type: {payload.rule_type}"}), 400

        pid = payload.policy_id or f"R{db.query(Policy).count() + 1}"
        if db.query(Policy).filter(Policy.policy_id == pid).first():
            return jsonify({"error": f"Policy ID {pid} already exists."}), 409

        pol = Policy(
            policy_id=pid,
            name=payload.name,
            description=payload.description,
            category=payload.category,
            rule_type=payload.rule_type,
            conditions_json=payload.conditions,
            parameters_json=payload.parameters,
            effective_date=date.fromisoformat(payload.effective_date) if payload.effective_date else date.fromisoformat(Config.REFERENCE_DATE),
            is_active=payload.is_active,
            version=1,
        )
        db.add(pol)
        db.flush()

        db.add(PolicyVersion(
            policy_db_id=pol.id,
            policy_id=pol.policy_id,
            version=1,
            snapshot_json=serialize_policy(pol),
            change_reason=payload.change_reason or "Initial creation",
        ))
        db.commit()
        db.refresh(pol)
        return jsonify({"policy": serialize_policy(pol)}), 201
    except Exception as exc:
        db.rollback()
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@policy_bp.route("/<policy_id>", methods=["PUT"])
@require_role(ROLE_FINANCE)
def update_policy(policy_id: str):
    db = SessionLocal()
    try:
        pol = db.query(Policy).filter(Policy.policy_id == policy_id).first()
        if not pol:
            return jsonify({"error": f"Policy {policy_id} not found."}), 404

        payload = PolicyUpdateSchema.model_validate(request.get_json(force=True) or {})
        if payload.name is not None:
            pol.name = payload.name
        if payload.description is not None:
            pol.description = payload.description
        if payload.category is not None:
            pol.category = payload.category
        if payload.rule_type is not None:
            if payload.rule_type not in ALLOWED_RULE_TYPES:
                return jsonify({"error": f"Unsupported rule_type: {payload.rule_type}"}), 400
            pol.rule_type = payload.rule_type
        if payload.conditions is not None:
            pol.conditions_json = payload.conditions
        if payload.parameters is not None:
            pol.parameters_json = payload.parameters
        if payload.effective_date is not None:
            pol.effective_date = date.fromisoformat(payload.effective_date)
        if payload.is_active is not None:
            pol.is_active = payload.is_active

        pol.version += 1
        db.flush()

        db.add(PolicyVersion(
            policy_db_id=pol.id,
            policy_id=pol.policy_id,
            version=pol.version,
            snapshot_json=serialize_policy(pol),
            changed_by=payload.changed_by or "Finance Executive",
            change_reason=payload.change_reason or "Policy updated",
        ))
        db.commit()
        db.refresh(pol)
        return jsonify({"policy": serialize_policy(pol)})
    except Exception as exc:
        db.rollback()
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()


@policy_bp.route("/<policy_id>", methods=["DELETE"])
@require_role(ROLE_FINANCE)
def delete_policy(policy_id: str):
    db = SessionLocal()
    try:
        pol = db.query(Policy).filter(Policy.policy_id == policy_id).first()
        if not pol:
            return jsonify({"error": f"Policy {policy_id} not found."}), 404
        if policy_id in {f"P{i}" for i in range(1, 13)}:
            pol.is_active = False
            pol.version += 1
            db.commit()
            return jsonify({"message": f"Core policy {policy_id} disabled."})
        db.delete(pol)
        db.commit()
        return jsonify({"message": f"Policy {policy_id} deleted."})
    except Exception:
        db.rollback()
        return jsonify({"error": f"Failed to delete policy {policy_id}."}), 500
    finally:
        db.close()


@policy_bp.route("/versions", methods=["GET"])
@require_role(ROLE_FINANCE)
def list_policy_versions():
    db = SessionLocal()
    try:
        versions = db.query(PolicyVersion).order_by(PolicyVersion.created_at.desc()).limit(100).all()
        return jsonify({
            "versions": [
                {
                    "id": v.id,
                    "policy_id": v.policy_id,
                    "version": v.version,
                    "snapshot": v.snapshot_json,
                    "changed_by": v.changed_by,
                    "change_reason": v.change_reason,
                    "created_at": v.created_at.isoformat() if v.created_at else None,
                }
                for v in versions
            ]
        })
    finally:
        db.close()


@policy_bp.route("/reset", methods=["POST"])
@require_role(ROLE_FINANCE)
def reset_policies():
    db = SessionLocal()
    try:
        path = Config.POLICIES_DIR / "default_policies.json"
        with open(path, "r", encoding="utf-8") as f:
            defaults = json.load(f)

        default_ids = {d["policy_id"] for d in defaults}
        # Disable custom policies
        for p in db.query(Policy).all():
            if p.policy_id not in default_ids:
                p.is_active = False

        for d in defaults:
            pol = db.query(Policy).filter(Policy.policy_id == d["policy_id"]).first()
            if pol:
                pol.name = d["name"]
                pol.description = d["description"]
                pol.category = d["category"]
                pol.rule_type = d["rule_type"]
                pol.conditions_json = d["conditions"]
                pol.parameters_json = d["parameters"]
                pol.is_active = d["is_active"]
                pol.version += 1
            else:
                pol = Policy(
                    policy_id=d["policy_id"],
                    name=d["name"],
                    description=d["description"],
                    category=d["category"],
                    rule_type=d["rule_type"],
                    conditions_json=d["conditions"],
                    parameters_json=d["parameters"],
                    effective_date=date.fromisoformat(Config.REFERENCE_DATE),
                    is_active=d["is_active"],
                    version=1,
                )
                db.add(pol)
            db.flush()
            db.add(PolicyVersion(
                policy_db_id=pol.id,
                policy_id=pol.policy_id,
                version=pol.version,
                snapshot_json=serialize_policy(pol),
                change_reason="Reset to Meridian Services defaults",
            ))

        db.commit()
        return jsonify({"message": "Policies restored to Meridian Services defaults."})
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to reset policies to defaults."}), 500
    finally:
        db.close()


@policy_bp.route("/re-audit-all", methods=["POST"])
@require_role(ROLE_FINANCE)
def re_audit_all_claims():
    db = SessionLocal()
    try:
        claims = db.query(Claim).all()
        count = 0
        for c in claims:
            run_claim_audit(db, c, actor="Policy Change Re-Audit")
            count += 1
        return jsonify({"message": f"Re-audited {count} claims against active policies.", "count": count})
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to re-audit all claims."}), 500
    finally:
        db.close()
