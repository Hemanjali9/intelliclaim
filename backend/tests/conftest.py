import json
import sys
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

import database  # noqa: E402
from models import Employee, Policy, TripProject, User  # noqa: E402
from services.auth_service import ROLE_EMPLOYEE, ROLE_FINANCE, hash_password  # noqa: E402


@pytest.fixture()
def test_db(tmp_path, monkeypatch):
    db_file = tmp_path / "test_auditor.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False}, future=True)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)

    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", TestingSessionLocal)

    # Also patch SessionLocal imported by route modules and auth middleware
    for mod_name in [
        "app",
        "middleware.auth",
        "routes.auth_routes",
        "routes.employee_routes",
        "routes.notification_routes",
        "routes.claim_routes",
        "routes.receipt_routes",
        "routes.audit_routes",
        "routes.finance_routes",
        "routes.dashboard_routes",
        "routes.policy_routes",
        "routes.report_routes",
        "routes.settings_routes",
    ]:
        try:
            mod = __import__(mod_name, fromlist=["*"])
            if hasattr(mod, "SessionLocal"):
                monkeypatch.setattr(mod, "SessionLocal", TestingSessionLocal)
        except Exception:
            pass

    import app as app_module
    monkeypatch.setattr(app_module, "init_db", lambda: database.Base.metadata.create_all(bind=engine))

    database.Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()

    # Seed employees
    with open(ROOT_DIR / "sample_data" / "employees.json", "r", encoding="utf-8") as f:
        for e in json.load(f):
            db.add(Employee(**e))
    # Seed trips
    with open(ROOT_DIR / "sample_data" / "trips_projects.json", "r", encoding="utf-8") as f:
        for t in json.load(f):
            db.add(TripProject(
                code=t["code"], type=t["type"], name=t["name"], city=t["city"],
                start_date=date.fromisoformat(t["start_date"]),
                end_date=date.fromisoformat(t["end_date"]),
                employee_id=t.get("employee_id"),
            ))
    # Seed policies P1-P12
    with open(BACKEND_DIR / "policies" / "default_policies.json", "r", encoding="utf-8") as f:
        for p in json.load(f):
            db.add(Policy(
                policy_id=p["policy_id"], name=p["name"], description=p["description"],
                category=p["category"], rule_type=p["rule_type"],
                conditions_json=p["conditions"], parameters_json=p["parameters"],
                effective_date=date(2026, 12, 22), is_active=True, version=1,
            ))
    # Seed test users
    db.add(User(
        employee_id="E028",
        full_name="Rahul Verghese",
        email="finance@meridian.com",
        password_hash=hash_password("FinanceTest@123"),
        role=ROLE_FINANCE,
        department="Consulting",
        designation="Finance Head",
        is_active=True,
    ))
    db.add(User(
        employee_id="E001",
        full_name="Aarav Mehta",
        email="emp001@example.com",
        password_hash=hash_password("EmployeeTest@123"),
        role=ROLE_EMPLOYEE,
        department="Sales",
        designation="Consultant",
        is_active=True,
    ))
    db.add(User(
        employee_id="E002",
        full_name="Sneha Reddy",
        email="emp002@example.com",
        password_hash=hash_password("EmployeeTest@123"),
        role=ROLE_EMPLOYEE,
        department="Delivery",
        designation="Consultant",
        is_active=True,
    ))
    db.add(User(
        employee_id="E003",
        full_name="Rohit Kumar",
        email="inactive@example.com",
        password_hash=hash_password("InactiveTest@123"),
        role=ROLE_EMPLOYEE,
        department="Support",
        designation="Consultant",
        is_active=False,
    ))
    db.commit()
    try:
        yield db
    finally:
        db.close()
        engine.dispose()


@pytest.fixture()
def client(test_db):
    from app import create_app
    flask_app = create_app()
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as c:
        yield c


def _login_headers(client, email, password):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.get_json()}"
    token = res.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def finance_headers(client):
    return _login_headers(client, "finance@meridian.com", "FinanceTest@123")


@pytest.fixture()
def emp1_headers(client):
    return _login_headers(client, "emp001@example.com", "EmployeeTest@123")


@pytest.fixture()
def emp2_headers(client):
    return _login_headers(client, "emp002@example.com", "EmployeeTest@123")
