# Final Repair and Test Report — Expense Claim Auditor

## 1. Root Causes of `"Request failed with status code 500"`
1. **Vite Proxy HTTP 500 When Flask Backend Is Stopped**:
   - The Flask backend was not running on `http://127.0.0.1:5000`.
   - When Vite (`http://127.0.0.1:5173`) proxied `/api/*` requests to an unreachable backend, it returned an empty **HTTP 500 Internal Server Error** response without JSON.
   - Because `error.response` existed (status `500`) without `data.error`, the Axios interceptor in `frontend/src/services/api.js` fell back to Axios's raw `error.message`: `"Request failed with status code 500"`.
2. **Real Backend HTTP 500 Exceptions Found via Traceback Testing**:
   - `GET /api/claims?page=abc` / `?per_page=xyz`:
     - `ValueError: invalid literal for int() with base 10: 'abc'` in `backend/routes/claim_routes.py` (`list_claims`).
   - `GET /api/claims?date_from=invalid` / `?date_to=...`:
     - `ValueError: Invalid isoformat string: 'invalid'` in `backend/routes/claim_routes.py` (`list_claims`).
   - `GET /api/claims?sort_by=employee` (or any SQLAlchemy relationship attribute):
     - `NotImplementedError: <function desc_op>` in `backend/routes/claim_routes.py` (`list_claims`) because `getattr(Claim, sort_by)` allowed non-column relationships.
   - `GET /api/reports`:
     - Returned HTML **404 Not Found** instead of a JSON response.
   - **Potential `None` formatting 500 in report exports**:
     - `backend/services/report_generator.py` formatted `c.claimed_amount`, `c.eligible_amount`, `c.excess_amount`, `c.non_reimbursable_amount` with `:.2f` without guarding against `None`.
   - **Missing rollback & JSON error handlers**:
     - `delete_claim`, `audit_claim`, `re_audit_claim`, `delete_policy`, `reset_policies`, `re_audit_all_claims`, and `update_settings` lacked `try/except` with `db.rollback()`.

## 2. Fixes Applied

### Backend
- [backend/routes/claim_routes.py](file:///c:/Users/jonna/OneDrive/Desktop/ai%20claim/backend/routes/claim_routes.py):
  - Added safe integer parsing (`400`) for `page` and `per_page`.
  - Added safe ISO date validation (`400`) for `date_from` and `date_to`.
  - Added `ALLOWED_SORT_COLUMNS` allowlist for `sort_by` so relationship names can never trigger `NotImplementedError`.
  - Added `joinedload(Claim.employee)` and `selectinload(Claim.receipts)` for query safety/performance.
  - Added `try/except` with `db.rollback()` in `delete_claim`.
- [backend/routes/report_routes.py](file:///c:/Users/jonna/OneDrive/Desktop/ai%20claim/backend/routes/report_routes.py):
  - Added base `GET /api/reports` summary endpoint returning JSON totals and available report URLs.
- [backend/services/report_generator.py](file:///c:/Users/jonna/OneDrive/Desktop/ai%20claim/backend/services/report_generator.py):
  - Guarded all Decimal formatting with `float(x or 0):.2f` in both CSV and PDF exporters.
- [backend/routes/audit_routes.py](file:///c:/Users/jonna/OneDrive/Desktop/ai%20claim/backend/routes/audit_routes.py), [backend/routes/policy_routes.py](file:///c:/Users/jonna/OneDrive/Desktop/ai%20claim/backend/routes/policy_routes.py), [backend/routes/settings_routes.py](file:///c:/Users/jonna/OneDrive/Desktop/ai%20claim/backend/routes/settings_routes.py):
  - Added `try/except` with `db.rollback()` and clean JSON error responses.
- [backend/app.py](file:///c:/Users/jonna/OneDrive/Desktop/ai%20claim/backend/app.py):
  - Added JSON error handlers for `404` and `405` alongside `413` and `500` (no internal tracebacks exposed).

### Frontend
- [frontend/vite.config.js](file:///c:/Users/jonna/OneDrive/Desktop/ai%20claim/frontend/vite.config.js):
  - Added a Vite proxy `error` handler returning HTTP `503` JSON (`{"error": "Cannot reach Flask backend server (http://127.0.0.1:5000)..."}`) instead of an empty HTTP `500`.
- [frontend/src/services/api.js](file:///c:/Users/jonna/OneDrive/Desktop/ai%20claim/frontend/src/services/api.js):
  - Enhanced the Axios response interceptor to include the affected operation (`METHOD /api/...`), distinguish network errors, backend JSON errors, HTTP 500, and HTTP 502/503/504 errors cleanly, and attach `status` and `operation` to the rejected error without retry loops.

## 3. Verification Results
- **Pytest Regression Suite (`cd backend; pytest -v`)**: **11 passed, 0 failed** (`4.74s`).
- **10-Round API & Edge-Case Verification**: **25/25 checks passed, 0 HTTP 500s** (including previously crashing `?page=abc`, `?per_page=xyz`, `?date_from=invalid`, `?date_to=not-a-date`, `?sort_by=employee`, `/api/reports`, `/api/reports/*`, `/api/settings`, JSON `404` and `405`).
- **Receipt Upload & Extraction (`scripts/run_10_round_audit.py`)**: Passed (`GET /api/health` 200 OK, dashboard/claims/policies 200 OK, PDF upload + extract `24.92 ms` with `source=fallback`, PNG upload + pHash/SHA-256 verified).
- **Frontend Production Build (`cd frontend; npm run build`)**: **Succeeded** in `7.69s` with 0 errors.

## 4. Note on Running the App Locally
- Start both servers outside any sandbox using `./start_dev.ps1` (or start Flask in `backend/` with `python app.py` and Vite in `frontend/` with `npm run dev`).
- `GROQ_API_KEY` is currently not set in `backend/.env`, so extraction uses the deterministic fallback parser until a key is added.
