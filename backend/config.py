import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent

load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "meridian-expense-auditor-dev-key")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", SECRET_KEY + "-jwt")
    JWT_ALGORITHM = "HS256"
    JWT_ACCESS_EXPIRY_HOURS = int(os.environ.get("JWT_ACCESS_EXPIRY_HOURS", "8"))
    JWT_REFRESH_EXPIRY_DAYS = int(os.environ.get("JWT_REFRESH_EXPIRY_DAYS", "7"))
    FINANCE_INVITE_CODE = os.environ.get("FINANCE_INVITE_CODE", "MERIDIAN-FIN-2026").strip()
    GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
    _raw_db_url = os.environ.get("DATABASE_URL", f"sqlite:///{BASE_DIR / 'expense_auditor.db'}")
    if _raw_db_url.startswith("sqlite:///") and not _raw_db_url.startswith("sqlite:////"):
        _rel_db = _raw_db_url[len("sqlite:///"):]
        if not Path(_rel_db).is_absolute():
            _raw_db_url = f"sqlite:///{(BASE_DIR / _rel_db).resolve()}"
    DATABASE_URL = _raw_db_url
    UPLOAD_FOLDER = Path(os.environ.get("UPLOAD_FOLDER", BASE_DIR / "uploads"))
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_CONTENT_LENGTH_MB", "16")) * 1024 * 1024
    MAX_PDF_PAGES = int(os.environ.get("MAX_PDF_PAGES", "20"))
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "pdf"}

    GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "").strip()
    GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

    @classmethod
    def get_groq_key_status(cls) -> tuple[bool, str, str]:
        """Return (is_usable, status_code, safe_message) without ever exposing the key."""
        key = (os.environ.get("GROQ_API_KEY") or cls.GROQ_API_KEY or "").strip()
        if not key:
            env_exists = (BASE_DIR / ".env").exists()
            if not env_exists:
                return (
                    False,
                    "missing_env_file",
                    "backend/.env file not found (GROQ_API_KEY is not loaded into the Flask environment).",
                )
            return (
                False,
                "missing_api_key",
                "GROQ_API_KEY is not set in backend/.env or the process environment.",
            )
        if key.lower() in {"your_groq_api_key_here", "gsk_your_key_here", "changeme", "none"}:
            return (
                False,
                "placeholder_api_key",
                "GROQ_API_KEY is still set to a placeholder value in backend/.env.",
            )
        return True, "configured", "GROQ_API_KEY is loaded."

    CORS_ORIGINS = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"
        ).split(",")
        if origin.strip()
    ]

    REFERENCE_DATE = os.environ.get("REFERENCE_DATE", "2026-12-22")
    SAMPLE_DATA_DIR = PROJECT_ROOT / "sample_data"
    POLICIES_DIR = BASE_DIR / "policies"
