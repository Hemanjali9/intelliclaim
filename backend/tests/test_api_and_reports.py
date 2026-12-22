def test_full_api_and_finance_workflow(client, finance_headers, emp1_headers):
    # Health (public)
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"

    # Employee creates claim
    res = client.post("/api/claims", headers=emp1_headers, json={
        "employee_id": "E001",
        "expense_date": "2026-12-18",
        "city": "Hyderabad",
        "category": "Meals",
        "trip_project_code": "TR-101",
        "business_purpose": "Client workshop lunch",
        "employee_note": "టీమ్ లంచ్ బిల్లు (Team lunch)",
        "line_items": [
            {"description": "Team Lunch", "category": "Meals", "total_amount": 850.00, "has_receipt": True}
        ],
    })
    assert res.status_code == 201
    claim_id = res.get_json()["claim"]["id"]

    # Attempting final approval before manager approval should fail (400)
    bad_app = client.post(f"/api/claims/{claim_id}/approve", headers=finance_headers, json={"approval_level": "final"})
    assert bad_app.status_code == 400

    # Manager approval then Final approval succeeds
    m_app = client.post(f"/api/claims/{claim_id}/approve", headers=finance_headers, json={"approval_level": "manager"})
    assert m_app.status_code == 200
    f_app = client.post(f"/api/claims/{claim_id}/approve", headers=finance_headers, json={"approval_level": "final"})
    assert f_app.status_code == 200
    assert f_app.get_json()["claim"]["final_decision"] == "Approved"

    # Dashboard reflects claim
    dash = client.get("/api/dashboard/summary", headers=finance_headers)
    assert dash.status_code == 200
    assert dash.get_json()["approved_claims"] >= 1

    # CSV and PDF exports
    csv_res = client.get("/api/reports/export/csv", headers=finance_headers)
    assert csv_res.status_code == 200
    assert b"Claim Code" in csv_res.data

    pdf_res = client.get("/api/reports/export/pdf", headers=finance_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.data.startswith(b"%PDF")
