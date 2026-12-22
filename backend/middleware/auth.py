from functools import wraps
from typing import Optional
import jwt
from flask import g, jsonify, request

from database import SessionLocal
from models import Claim, Receipt, User
from services.auth_service import ROLE_FINANCE, decode_token


def _extract_bearer_token() -> Optional[str]:
    auth_header = request.headers.get("Authorization", "").strip()
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    # Fallback cookie support for download/preview links if needed
    cookie_token = request.cookies.get("intelliclaim_token", "").strip()
    if cookie_token:
        return cookie_token
    # Query param token strictly for GET file previews when browser img/iframe cannot set headers
    if request.method == "GET" and request.path.endswith("/file"):
        q_token = request.args.get("token", "").strip()
        if q_token:
            return q_token
    return None


def authenticate_request():
    """Verify JWT and return (User, error_response_tuple_or_None)."""
    token = _extract_bearer_token()
    if not token:
        return None, (jsonify({"error": "Authentication required. Please log in."}), 401)
    try:
        payload = decode_token(token, expected_type="access")
        user_id = int(payload["sub"])
    except jwt.ExpiredSignatureError:
        return None, (jsonify({"error": "Session expired. Please log in again.", "code": "token_expired"}), 401)
    except Exception:
        return None, (jsonify({"error": "Invalid authentication token."}), 401)

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            return None, (jsonify({"error": "Account is inactive or not found."}), 401)
        g.current_user_id = user.id
        g.current_user_role = user.role
        g.current_employee_id = user.employee_id
        g.current_user_name = user.full_name
        g.current_user_email = user.email
        # Detach safe attributes so caller can inspect outside this session
        return user, None
    finally:
        db.close()


def require_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        _user, err = authenticate_request()
        if err is not None:
            return err
        return fn(*args, **kwargs)
    return wrapper


def require_role(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            _user, err = authenticate_request()
            if err is not None:
                return err
            if g.current_user_role not in allowed_roles:
                return jsonify({"error": "Access denied. You do not have permission for this action."}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def is_finance_user() -> bool:
    return getattr(g, "current_user_role", None) == ROLE_FINANCE


def can_access_claim(claim: Claim) -> bool:
    if is_finance_user():
        return True
    emp_id = getattr(g, "current_employee_id", None)
    return bool(emp_id and claim.employee_id == emp_id)


def can_access_receipt(db, receipt: Receipt) -> bool:
    if is_finance_user():
        return True
    if not receipt.claim_id:
        # Unlinked draft receipt uploaded in current session; allow access
        return True
    claim = db.query(Claim).filter(Claim.id == receipt.claim_id).first()
    if not claim:
        return False
    return can_access_claim(claim)
