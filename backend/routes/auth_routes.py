import hmac
import re
from datetime import datetime, timezone
from flask import Blueprint, g, jsonify, request
import jwt

from config import Config
from database import SessionLocal
from middleware.auth import require_auth
from models import Employee, User
from services.auth_service import (
    ROLE_EMPLOYEE,
    ROLE_FINANCE,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_redirect_path,
    hash_password,
    serialize_user,
    verify_password,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_password_strength(password: str) -> str | None:
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not any(c.isupper() for c in password):
        return "Password must include at least one uppercase letter."
    if not any(c.islower() for c in password):
        return "Password must include at least one lowercase letter."
    if not any(c.isdigit() for c in password):
        return "Password must include at least one number."
    return None


def _issue_session_response(user: User, status_code: int = 200):
    access_token = create_access_token(user)
    refresh_token = create_refresh_token(user)
    return jsonify({
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer",
        "user": serialize_user(user),
        "redirect_to": get_redirect_path(user.role),
    }), status_code


def _authenticate_user(identifier: str, password: str, required_role: str | None = None):
    raw_id = str(identifier or "").strip()
    if not raw_id or not password:
        return None, (jsonify({"error": "Credentials are required."}), 400)

    db = SessionLocal()
    try:
        user = None
        if "@" in raw_id:
            if not _EMAIL_RE.match(raw_id.lower()):
                return None, (jsonify({"error": "Please enter a valid email address."}), 400)
            user = db.query(User).filter(User.email == raw_id.lower()).first()
        elif required_role == ROLE_EMPLOYEE:
            # Allow Employee login by Employee ID (case-insensitive)
            user = db.query(User).filter(User.employee_id == raw_id.upper()).first()
        else:
            return None, (jsonify({"error": "Please enter a valid official email address."}), 400)

        if not user or not verify_password(password, user.password_hash):
            return None, (jsonify({"error": "Invalid credentials."}), 401)
        if required_role and user.role != required_role:
            role_label = "Employee Portal" if required_role == ROLE_EMPLOYEE else "Finance Executive Portal"
            return None, (
                jsonify({"error": f"This account is not authorized for the {role_label}."}),
                403,
            )
        if (getattr(user, "registration_status", None) or "APPROVED") == "PENDING":
            return None, (jsonify({"error": "Your registration is pending administrator approval."}), 403)
        if (getattr(user, "registration_status", None) or "APPROVED") == "REJECTED":
            return None, (jsonify({"error": "Your registration was rejected. Contact your administrator."}), 403)
        if not user.is_active:
            return None, (jsonify({"error": "Your account is inactive. Please contact your administrator."}), 403)

        user.last_login = datetime.now(timezone.utc)
        db.commit()
        db.refresh(user)
        return user, None
    finally:
        db.close()


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    user, err = _authenticate_user(data.get("email"), str(data.get("password") or ""), required_role=None)
    if err:
        return err
    return _issue_session_response(user)


@auth_bp.route("/employee/login", methods=["POST"])
def employee_login():
    data = request.get_json(silent=True) or {}
    identifier = data.get("identifier") or data.get("email") or data.get("employee_id")
    user, err = _authenticate_user(identifier, str(data.get("password") or ""), required_role=ROLE_EMPLOYEE)
    if err:
        return err
    return _issue_session_response(user)


@auth_bp.route("/finance/login", methods=["POST"])
def finance_login():
    data = request.get_json(silent=True) or {}
    user, err = _authenticate_user(data.get("email"), str(data.get("password") or ""), required_role=ROLE_FINANCE)
    if err:
        return err
    return _issue_session_response(user)


@auth_bp.route("/google", methods=["POST"])
def google_auth():
    """
    Verify a Google Identity Services ID token and sign in or register
    with strict role separation between EMPLOYEE and FINANCE_EXECUTIVE portals.
    """
    import secrets
    from google.auth.transport import requests as google_requests
    from google.oauth2 import id_token

    if not Config.GOOGLE_CLIENT_ID:
        return jsonify({"error": "Google Sign-In is not configured on the server."}), 503

    data = request.get_json(silent=True) or {}
    credential = str(data.get("credential") or "").strip()
    portal = str(data.get("portal") or ROLE_EMPLOYEE).strip().upper()
    invite_code = str(data.get("invite_code") or "").strip()

    if not credential:
        return jsonify({"error": "Google credential token is required."}), 400
    if portal not in (ROLE_EMPLOYEE, ROLE_FINANCE):
        return jsonify({"error": "Invalid portal selection."}), 400

    try:
        idinfo = id_token.verify_oauth2_token(
            credential,
            google_requests.Request(),
            Config.GOOGLE_CLIENT_ID,
        )
    except Exception:
        return jsonify({"error": "Invalid or expired Google sign-in token."}), 401

    if not idinfo.get("email_verified"):
        return jsonify({"error": "Google email address is not verified."}), 401

    email = str(idinfo.get("email") or "").strip().lower()
    full_name = str(idinfo.get("name") or email.split("@")[0]).strip()[:120]
    if not email:
        return jsonify({"error": "Google account did not return an email address."}), 400

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == email).first()
        if user:
            if user.role != portal:
                label = "Employee Portal" if portal == ROLE_EMPLOYEE else "Finance Executive Portal"
                return jsonify({"error": f"This Google account is not authorized for the {label}."}), 403
            if not user.is_active:
                return jsonify({"error": "Your account is inactive. Please contact your administrator."}), 403
            if (getattr(user, "registration_status", None) or "APPROVED") != "APPROVED":
                return jsonify({"error": "Your account is not approved yet."}), 403
            user.last_login = datetime.now(timezone.utc)
            db.commit()
            db.refresh(user)
            return _issue_session_response(user)

        # New user via Google OAuth
        if portal == ROLE_FINANCE:
            if not invite_code or not hmac.compare_digest(invite_code, Config.FINANCE_INVITE_CODE):
                return jsonify({
                    "error": "No Finance Executive account found for this Google email. Provide a valid Finance registration code to register."
                }), 403

        # Match existing Meridian Employee by email or generate a safe new Employee ID
        emp = db.query(Employee).filter(Employee.email == email).first()
        if emp:
            emp_id = emp.employee_id
            dept = emp.department
            desig = emp.designation
        else:
            prefix = "F" if portal == ROLE_FINANCE else "G"
            emp_id = f"{prefix}{db.query(Employee).count() + 1:03d}"
            while db.query(Employee).filter(Employee.employee_id == emp_id).first():
                emp_id = f"{prefix}{secrets.randbelow(9000) + 1000}"
            dept = "Finance" if portal == ROLE_FINANCE else "General"
            desig = "Finance Executive" if portal == ROLE_FINANCE else "Employee"
            db.add(Employee(
                employee_id=emp_id,
                name=full_name,
                email=email,
                department=dept,
                designation=desig,
                base_city="Hyderabad",
            ))
            db.flush()

        user = User(
            employee_id=emp_id,
            full_name=full_name,
            email=email,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            role=portal,
            department=dept,
            designation=desig,
            registration_status="APPROVED",
            is_active=True,
            last_login=datetime.now(timezone.utc),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return _issue_session_response(user, status_code=201)
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to complete Google sign-in."}), 500
    finally:
        db.close()


@auth_bp.route("/employee/register", methods=["POST"])
def employee_register():
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name") or "").strip()
    employee_id = str(data.get("employee_id") or "").strip().upper()
    email = str(data.get("email") or "").strip().lower()
    department = str(data.get("department") or "").strip()
    designation = str(data.get("designation") or "").strip()
    password = str(data.get("password") or "")
    confirm_password = str(data.get("confirm_password") or "")

    if not all([full_name, employee_id, email, department, designation, password]):
        return jsonify({"error": "All fields are required."}), 400
    if not _EMAIL_RE.match(email):
        return jsonify({"error": "Please enter a valid official email address."}), 400
    if not re.match(r"^[A-Z0-9\-]{2,20}$", employee_id):
        return jsonify({"error": "Employee ID must be 2–20 alphanumeric characters (e.g. E006)."}), 400
    if confirm_password and password != confirm_password:
        return jsonify({"error": "Passwords do not match."}), 400
    pw_err = _validate_password_strength(password)
    if pw_err:
        return jsonify({"error": pw_err}), 400

    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == email).first():
            return jsonify({"error": "An account with this email already exists."}), 409
        if db.query(User).filter(User.employee_id == employee_id).first():
            return jsonify({"error": "An account with this Employee ID already exists."}), 409

        # Link to existing Meridian Employee record if present; otherwise create one safely
        emp = db.query(Employee).filter(Employee.employee_id == employee_id).first()
        if not emp:
            emp = Employee(
                employee_id=employee_id,
                name=full_name[:120],
                email=email[:120],
                department=department[:80],
                designation=designation[:80],
                base_city=str(data.get("base_city") or "Hyderabad").strip()[:80],
            )
            db.add(emp)
            db.flush()

        # ALWAYS assign EMPLOYEE role server-side (never trust frontend role)
        user = User(
            employee_id=employee_id,
            full_name=full_name[:120],
            email=email[:120],
            password_hash=hash_password(password),
            role=ROLE_EMPLOYEE,
            department=department[:80],
            designation=designation[:80],
            registration_status="APPROVED",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return jsonify({
            "message": "Employee account created successfully.",
            "user": serialize_user(user),
        }), 201
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to create employee account."}), 500
    finally:
        db.close()


@auth_bp.route("/finance/register", methods=["POST"])
def finance_register():
    data = request.get_json(silent=True) or {}
    full_name = str(data.get("full_name") or "").strip()
    employee_id = str(data.get("employee_id") or "").strip().upper()
    email = str(data.get("email") or "").strip().lower()
    department = str(data.get("department") or "Finance").strip()
    designation = str(data.get("designation") or "Finance Executive").strip()
    password = str(data.get("password") or "")
    confirm_password = str(data.get("confirm_password") or "")
    invite_code = str(data.get("invite_code") or "").strip()

    if not all([full_name, employee_id, email, department, designation, password, invite_code]):
        return jsonify({"error": "All fields including the authorized registration code are required."}), 400
    if not _EMAIL_RE.match(email):
        return jsonify({"error": "Please enter a valid official company email address."}), 400
    if confirm_password and password != confirm_password:
        return jsonify({"error": "Passwords do not match."}), 400
    pw_err = _validate_password_strength(password)
    if pw_err:
        return jsonify({"error": pw_err}), 400

    expected_code = Config.FINANCE_INVITE_CODE
    if not expected_code or not hmac.compare_digest(invite_code, expected_code):
        return jsonify({"error": "Invalid or unauthorized Finance Executive registration code."}), 403

    db = SessionLocal()
    try:
        if db.query(User).filter(User.email == email).first():
            return jsonify({"error": "An account with this email already exists."}), 409
        if db.query(User).filter(User.employee_id == employee_id).first():
            return jsonify({"error": "An account with this Employee ID already exists."}), 409

        # Ensure FK employee record exists if needed
        if not db.query(Employee).filter(Employee.employee_id == employee_id).first():
            db.add(Employee(
                employee_id=employee_id,
                name=full_name[:120],
                email=email[:120],
                department=department[:80],
                designation=designation[:80],
                base_city="Hyderabad",
            ))
            db.flush()

        # Assign FINANCE_EXECUTIVE role strictly on backend after invite verification
        user = User(
            employee_id=employee_id,
            full_name=full_name[:120],
            email=email[:120],
            password_hash=hash_password(password),
            role=ROLE_FINANCE,
            department=department[:80],
            designation=designation[:80],
            registration_status="APPROVED",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return jsonify({
            "message": "Finance Executive account registered successfully.",
            "user": serialize_user(user),
        }), 201
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to register Finance Executive account."}), 500
    finally:
        db.close()


@auth_bp.route("/logout", methods=["POST"])
def logout():
    resp = jsonify({"message": "Logged out successfully."})
    resp.delete_cookie("intelliclaim_token")
    return resp


@auth_bp.route("/me", methods=["GET"])
@require_auth
def me():
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == g.current_user_id).first()
        if not user:
            return jsonify({"error": "User not found."}), 404
        return jsonify({
            "user": serialize_user(user),
            "redirect_to": get_redirect_path(user.role),
        })
    finally:
        db.close()


@auth_bp.route("/refresh", methods=["POST"])
def refresh():
    data = request.get_json(silent=True) or {}
    token = str(data.get("refresh_token") or "").strip()
    if not token:
        return jsonify({"error": "Refresh token is required."}), 400
    try:
        payload = decode_token(token, expected_type="refresh")
        user_id = int(payload["sub"])
    except jwt.ExpiredSignatureError:
        return jsonify({"error": "Refresh token expired. Please log in again."}), 401
    except Exception:
        return jsonify({"error": "Invalid refresh token."}), 401

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            return jsonify({"error": "Account is inactive or not found."}), 401
        return jsonify({
            "access_token": create_access_token(user),
            "refresh_token": create_refresh_token(user),
            "user": serialize_user(user),
        })
    finally:
        db.close()


@auth_bp.route("/profile", methods=["PUT"])
@require_auth
def update_profile():
    """Allow authenticated user to update safe profile fields only (never role/is_active)."""
    data = request.get_json(silent=True) or {}
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == g.current_user_id).first()
        if not user:
            return jsonify({"error": "User not found."}), 404

        if "full_name" in data and str(data["full_name"]).strip():
            user.full_name = str(data["full_name"]).strip()[:120]
            if user.employee_id:
                emp = db.query(Employee).filter(Employee.employee_id == user.employee_id).first()
                if emp:
                    emp.name = user.full_name
        if "designation" in data and str(data["designation"]).strip():
            user.designation = str(data["designation"]).strip()[:80]
        if "department" in data and str(data["department"]).strip():
            user.department = str(data["department"]).strip()[:80]

        db.commit()
        db.refresh(user)
        return jsonify({"user": serialize_user(user), "message": "Profile updated successfully."})
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to update profile."}), 500
    finally:
        db.close()


@auth_bp.route("/change-password", methods=["POST"])
@require_auth
def change_password():
    data = request.get_json(silent=True) or {}
    current_pw = str(data.get("current_password") or "")
    new_pw = str(data.get("new_password") or "")
    confirm_pw = str(data.get("confirm_password") or "")

    if not current_pw or not new_pw:
        return jsonify({"error": "Current and new passwords are required."}), 400
    if confirm_pw and new_pw != confirm_pw:
        return jsonify({"error": "New passwords do not match."}), 400
    pw_err = _validate_password_strength(new_pw)
    if pw_err:
        return jsonify({"error": pw_err}), 400

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == g.current_user_id).first()
        if not user or not verify_password(current_pw, user.password_hash):
            return jsonify({"error": "Current password is incorrect."}), 401
        user.password_hash = hash_password(new_pw)
        db.commit()
        return jsonify({"message": "Password changed successfully."})
    except Exception:
        db.rollback()
        return jsonify({"error": "Failed to change password."}), 500
    finally:
        db.close()
