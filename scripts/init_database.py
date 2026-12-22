import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from database import init_db  # noqa: E402

if __name__ == "__main__":
    init_db()
    print("Database tables initialized successfully.")
