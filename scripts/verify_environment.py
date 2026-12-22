import importlib
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

MODULES = [
    "flask",
    "flask_cors",
    "sqlalchemy",
    "pydantic",
    "easyocr",
    "fitz",
    "PIL",
    "cv2",
    "imagehash",
    "groq",
    "langchain",
    "langchain_groq",
    "reportlab",
    "pytest",
]

if __name__ == "__main__":
    failed = []
    for m in MODULES:
        try:
            importlib.import_module(m)
            print(f"[OK] {m}")
        except Exception as exc:
            print(f"[FAIL] {m}: {exc}")
            failed.append(m)
    if failed:
        sys.exit(1)
    print("All required backend packages verified.")
