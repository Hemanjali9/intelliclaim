from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from models import User

ROLE_EMPLOYEE = "EMPLOYEE"
ROLE_FINANCE = "FINANCE_EXECUTIVE"
VALID_ROLES = {ROLE_EMPLOYEE, ROLE_FINANCE}


def hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256", salt_length=16)


def verify_password(password: str, password_hash: str) -> bool:
    if not password or not password_hash:
        return False
    return check_password_hash(password_hash, password)


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "employee_id": user.employee_id,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=Config.JWT_ACCESS_EXPIRY_HOURS)).timestamp()),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm=Config.JWT_ALGORITHM)


def create_refresh_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "type": "refresh",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=Config.JWT_REFRESH_EXPIRY_DAYS)).timestamp()),
    }
    return jwt.encode(payload, Config.JWT_SECRET_KEY, algorithm=Config.JWT_ALGORITHM)


def decode_token(token: str, expected_type: str = "access") -> dict:
    payload = jwt.decode(token, Config.JWT_SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError(f"Invalid token type: expected {expected_type}.")
    return payload


def serialize_user(user: User) -> dict:
    """Return safe user profile without password_hash or internal secrets."""
    return {
        "id": user.id,
        "employee_id": user.employee_id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "department": user.department,
        "designation": user.designation,
        "registration_status": getattr(user, "registration_status", None) or "APPROVED",
        "is_active": user.is_active,
        "last_login": user.last_login.isoformat() if user.last_login else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def get_redirect_path(role: Optional[str]) -> str:
    if role == ROLE_FINANCE:
        return "/finance/dashboard"
    return "/employee/dashboard"
