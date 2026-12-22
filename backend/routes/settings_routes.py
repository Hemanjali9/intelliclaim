from flask import Blueprint, jsonify, request
from config import Config
from database import SessionLocal
from middleware.auth import require_auth, require_role
from models import ApplicationSetting, Claim, Employee, Policy, Receipt
from services.auth_service import ROLE_FINANCE

settings_bp = Blueprint("settings", __name__, url_prefix="/api/settings")

DEFAULT_SETTINGS = {
    "interface_language": "en",
    "default_currency": "INR",
    "auto_translate_receipts": True,
    "company_name": "Meridian Services Pvt Ltd",
    "company_gstin": "36AAAAA0000A1Z5",
    "reference_date": Config.REFERENCE_DATE,
}


@settings_bp.route("", methods=["GET"])
@require_auth
def get_settings():
    db = SessionLocal()
    try:
        row = db.query(ApplicationSetting).filter(ApplicationSetting.key == "app_preferences").first()
        prefs = row.value_json if row else DEFAULT_SETTINGS
        groq_ok, groq_code, groq_msg = Config.get_groq_key_status()
        return jsonify({
            "settings": prefs,
            "stats": {
                "employees_count": db.query(Employee).count(),
                "claims_count": db.query(Claim).count(),
                "receipts_count": db.query(Receipt).count(),
                "active_policies_count": db.query(Policy).filter(Policy.is_active.is_(True)).count(),
                "groq_configured": groq_ok,
                "groq_status": groq_code,
                "groq_message": groq_msg,
                "groq_model": Config.GROQ_MODEL,
            },
        })
    finally:
        db.close()


@settings_bp.route("", methods=["PUT"])
@require_role(ROLE_FINANCE)
def update_settings():
    db = SessionLocal()
    try:
        data = request.get_json(force=True) or {}
        row = db.query(ApplicationSetting).filter(ApplicationSetting.key == "app_preferences").first()
        if row:
            merged = {**row.value_json, **data}
            row.value_json = merged
        else:
            merged = {**DEFAULT_SETTINGS, **data}
            row = ApplicationSetting(key="app_preferences", value_json=merged)
            db.add(row)
        db.commit()
        return jsonify({"settings": merged})
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to update settings."}), 500
    finally:
        db.close()
