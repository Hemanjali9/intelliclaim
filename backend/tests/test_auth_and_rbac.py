def test_login_redirects_and_invalid_credentials(client):
    # Employee login -> /employee/dashboard
    r_emp = client.post("/api/auth/login", json={"email": "emp001@example.com", "password": "EmployeeTest@123"})
    assert r_emp.status_code == 200
    body = r_emp.get_json()
    assert body["user"]["role"] == "EMPLOYEE"
    assert body["redirect_to"] == "/employee/dashboard"
    assert "password_hash" not in body["user"]

    # Finance login -> /finance/dashboard
    r_fin = client.post("/api/auth/login", json={"email": "finance@meridian.com", "password": "FinanceTest@123"})
    assert r_fin.status_code == 200
    f_body = r_fin.get_json()
    assert f_body["user"]["role"] == "FINANCE_EXECUTIVE"
    assert f_body["redirect_to"] == "/finance/dashboard"

    # Invalid password
    r_bad = client.post("/api/auth/login", json={"email": "emp001@example.com", "password": "wrong"})
    assert r_bad.status_code == 401

    # Invalid email format
    r_fmt = client.post("/api/auth/login", json={"email": "not-an-email", "password": "abc"})
    assert r_fmt.status_code == 400

    # Missing fields
    r_miss = client.post("/api/auth/login", json={})
    assert r_miss.status_code == 400

    # Inactive account blocked
    r_inact = client.post("/api/auth/login", json={"email": "inactive@example.com", "password": "InactiveTest@123"})
    assert r_inact.status_code == 403


def test_unauthenticated_blocked(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/claims").status_code == 401
    assert client.get("/api/dashboard/summary").status_code == 401
    assert client.get("/api/reports/export/csv").status_code == 401
    assert client.get("/api/notifications").status_code == 401


def test_rbac_and_idor_protection(client, finance_headers, emp1_headers, emp2_headers):
    # Employee 1 creates a claim
    c1 = client.post("/api/claims", headers=emp1_headers, json={
        "employee_id": "E002",  # attempt to spoof E002 -> backend must override to E001
        "expense_date": "2026-12-18",
        "city": "Hyderabad",
        "category": "Meals",
        "trip_project_code": "TR-101",
        "business_purpose": "Team meeting",
        "line_items": [{"description": "Lunch", "category": "Meals", "total_amount": 500, "has_receipt": True}],
    })
    assert c1.status_code == 201
    claim_data = c1.get_json()["claim"]
    assert claim_data["employee_id"] == "E001"  # spoofing prevented!
    claim_id = claim_data["id"]

    # Employee 2 CANNOT view Employee 1's claim (IDOR)
    assert client.get(f"/api/claims/{claim_id}", headers=emp2_headers).status_code == 403
    assert client.get(f"/api/claims/{claim_id}/audit-results", headers=emp2_headers).status_code == 403

    # Employee 1 CANNOT access finance-only endpoints
    assert client.get("/api/dashboard/summary", headers=emp1_headers).status_code == 403
    assert client.get("/api/reports/employees", headers=emp1_headers).status_code == 403
    assert client.post(f"/api/claims/{claim_id}/approve", headers=emp1_headers, json={"approval_level": "manager"}).status_code == 403
    assert client.post(f"/api/claims/{claim_id}/reject", headers=emp1_headers, json={"reason": "test"}).status_code == 403
    assert client.post("/api/policies/reset", headers=emp1_headers).status_code == 403

    # Employee CANNOT escalate own role via profile update
    prof = client.put("/api/auth/profile", headers=emp1_headers, json={"full_name": "Aarav M", "role": "FINANCE_EXECUTIVE"})
    assert prof.status_code == 200
    assert prof.get_json()["user"]["role"] == "EMPLOYEE"

    # Finance CAN view Employee 1's claim and request info
    assert client.get(f"/api/claims/{claim_id}", headers=finance_headers).status_code == 200
    req_info = client.post(f"/api/claims/{claim_id}/request-info", headers=finance_headers, json={"message": "Please clarify attendee list."})
    assert req_info.status_code == 200
    assert req_info.get_json()["claim"]["status"] == "NEEDS_INFORMATION"

    # Employee 1 received notification and can respond
    notifs = client.get("/api/notifications", headers=emp1_headers).get_json()
    assert notifs["unread_count"] >= 1
    nid = notifs["notifications"][0]["id"]
    assert client.put(f"/api/notifications/{nid}/read", headers=emp1_headers).status_code == 200

    resp = client.post(f"/api/claims/{claim_id}/respond", headers=emp1_headers, json={"message": "Attended with client lead."})
    assert resp.status_code == 200
    assert resp.get_json()["claim"]["status"] == "UNDER_REVIEW"

    # Finance received response notification
    fin_notifs = client.get("/api/notifications", headers=finance_headers).get_json()
    assert fin_notifs["unread_count"] >= 1
    assert client.put("/api/notifications/read-all", headers=finance_headers).status_code == 200


def test_role_specific_registration_and_strict_login(client):
    # Employee registers (attempting to send FINANCE_EXECUTIVE role must be ignored)
    r_reg = client.post("/api/auth/employee/register", json={
        "full_name": "Test Employee",
        "employee_id": "E099",
        "email": "e099@meridian.com",
        "department": "Sales",
        "designation": "Analyst",
        "password": "StrongPassword1",
        "confirm_password": "StrongPassword1",
        "role": "FINANCE_EXECUTIVE",
    })
    assert r_reg.status_code == 201
    assert r_reg.get_json()["user"]["role"] == "EMPLOYEE"

    # Duplicate employee registration blocked
    assert client.post("/api/auth/employee/register", json={
        "full_name": "Dup",
        "employee_id": "E099",
        "email": "e099@meridian.com",
        "department": "Sales",
        "designation": "Analyst",
        "password": "StrongPassword1",
    }).status_code == 409

    # Employee can login via Employee ID on /api/auth/employee/login
    r_emp_id = client.post("/api/auth/employee/login", json={
        "identifier": "E099",
        "password": "StrongPassword1",
    })
    assert r_emp_id.status_code == 200
    assert r_emp_id.get_json()["redirect_to"] == "/employee/dashboard"

    # Employee CANNOT login on Finance login endpoint
    r_emp_to_fin = client.post("/api/auth/finance/login", json={
        "email": "e099@meridian.com",
        "password": "StrongPassword1",
    })
    assert r_emp_to_fin.status_code == 403

    # Finance register WITHOUT valid invite code rejected (403)
    assert client.post("/api/auth/finance/register", json={
        "full_name": "Fake Fin",
        "employee_id": "F099",
        "email": "fakefin@meridian.com",
        "department": "Finance",
        "designation": "Finance Executive",
        "password": "StrongPassword1",
        "confirm_password": "StrongPassword1",
        "invite_code": "WRONG-CODE",
    }).status_code == 403

    # Finance register WITH valid invite code succeeds
    r_fin_reg = client.post("/api/auth/finance/register", json={
        "full_name": "Anita Finance",
        "employee_id": "F099",
        "email": "anita.fin@meridian.com",
        "department": "Finance",
        "designation": "Finance Executive",
        "password": "StrongPassword1",
        "confirm_password": "StrongPassword1",
        "invite_code": "MERIDIAN-FIN-2026",
    })
    assert r_fin_reg.status_code == 201
    assert r_fin_reg.get_json()["user"]["role"] == "FINANCE_EXECUTIVE"

    # Finance CANNOT login on Employee login endpoint
    assert client.post("/api/auth/employee/login", json={
        "identifier": "anita.fin@meridian.com",
        "password": "StrongPassword1",
    }).status_code == 403

    # Finance CAN login on Finance login endpoint
    r_fin_ok = client.post("/api/auth/finance/login", json={
        "email": "anita.fin@meridian.com",
        "password": "StrongPassword1",
    })
    assert r_fin_ok.status_code == 200
    assert r_fin_ok.get_json()["redirect_to"] == "/finance/dashboard"

    # Password change works
    tok = r_emp_id.get_json()["access_token"]
    r_pw = client.post("/api/auth/change-password", headers={"Authorization": f"Bearer {tok}"}, json={
        "current_password": "StrongPassword1",
        "new_password": "NewStrongPassword2",
        "confirm_password": "NewStrongPassword2",
    })
    assert r_pw.status_code == 200
    assert client.post("/api/auth/employee/login", json={
        "identifier": "e099@meridian.com",
        "password": "NewStrongPassword2",
    }).status_code == 200
