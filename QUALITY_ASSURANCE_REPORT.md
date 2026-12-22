# Quality Assurance Report — Expense Claim Auditor

## 1. Original Errors Discovered
1. **VS Code / Pylance `reportMissingImports` in `scripts/init_database.py` (1 issue) and `scripts/seed_database.py` (4 issues)**: Pylance flagged `database`, `config`, `models`, and `services.policy_engine` as unresolved imports because `backend/` was only added to `sys.path` at runtime.
2. **Relative SQLite Path Ambiguity (`backend/config.py`)**: If `DATABASE_URL=sqlite:///expense_auditor.db` was set in `.env`, running scripts from the repository root versus `backend/` resolved to different database files.
3. **Stale Audit Results Included in Dashboard & Reports (`dashboard_routes.py`, `report_routes.py`)**: `AuditResult` queries for violation distribution did not join `AuditRun` and filter `AuditRun.is_latest.is_(True)`, meaning historical pre-re-audit violations were double-counted.
4. **N+1 Query Pattern in Claim Serialization (`dashboard_routes.py`, `report_routes.py`)**: Fetching claims without `joinedload(Claim.employee)` and `selectinload(Claim.receipts)` triggered extra SQL queries per claim.
5. **PostCSS ESM Error (`frontend/postcss.config.js`)**: `module.exports` failed under `"type": "module"` in `package.json`.
6. **Large Single JS Bundle (`frontend/vite.config.js`, `frontend/src/App.jsx`)**: Initial production build produced a single `858.11 kB` (`251.68 kB` gzip) JS bundle with a Vite chunk-size warning.
7. **P12 Monthly Total Calculation Timing (`backend/services/policy_engine.py`)**: `monthly_emp_total_with_current` read `claim.claimed_amount` before summing `claim.line_items`, causing `requires_finance_head_approval` to evaluate `False` when `claimed_amount` had not been pre-populated.

## 2. Root Cause of Each Error
- **Editor imports**: Missing static workspace path configuration (`.vscode/settings.json` and `pyrightconfig.json`) for `backend/`.
- **SQLite path**: `sqlite:///expense_auditor.db` is CWD-relative unless anchored to `BASE_DIR`.
- **Violation counts**: `run_claim_audit()` correctly sets `is_latest=False` on superseded `AuditRun`s, but aggregate queries omitted the `AuditRun.is_latest` join filter.
- **PostCSS**: `package.json` uses ESM (`"type": "module"`), requiring `export default`.
- **Bundle size**: Eager imports of all 7 pages plus `recharts` and `framer-motion` in `App.jsx`.
- **P12**: Order of operations inside `run_claim_audit()`.

## 3. Files Modified & Created
- `.vscode/settings.json` (created)
- `pyrightconfig.json` (created)
- `backend/config.py` (relative SQLite path anchored to `backend/`)
- `backend/services/policy_engine.py` (`@lru_cache` on `_load_city_tiers()`, fixed `current_claim_total` calculation before P12 check)
- `backend/routes/dashboard_routes.py` (`AuditRun.is_latest` filter, `joinedload`/`selectinload`)
- `backend/routes/report_routes.py` (`AuditRun.is_latest` filter, `joinedload`)
- `frontend/postcss.config.js` (ESM `export default`)
- `frontend/vite.config.js` (`manualChunks` for `react-vendor`, `charts-vendor`, `motion-vendor`)
- `frontend/src/App.jsx` (`React.lazy` + `Suspense` route code-splitting)
- `scripts/run_10_round_audit.py` (live HTTP, CORS, upload, extraction, and timing verification)

## 4. Dependencies Installed or Verified
- **Python (verified via `scripts/verify_environment.py`)**: `flask 2.3.3`, `flask-cors 4.0.0`, `sqlalchemy 2.0.51`, `pydantic 2.13.4`, `easyocr 1.7.2`, `pymupdf 1.28.0`, `pillow 12.3.0`, `opencv-python-headless 5.1.0.95`, `imagehash 5.0.3`, `groq 0.37.1`, `langchain 1.3.15`, `langchain-groq 1.1.3`, `reportlab 4.5.1`, `pytest 9.1.1`, `python-dotenv 1.0.1`.
- **Frontend (installed via `npm install`, 247 packages)**: `react 18.3.1`, `react-dom 18.3.1`, `react-router-dom 6.28.1`, `axios 1.7.9`, `framer-motion 11.15.0`, `lucide-react 0.469.0`, `recharts 2.15.0`, `tailwindcss 3.4.17`, `vite 7.3.8`.

## 5. Database Issues Fixed
- Anchored relative SQLite URLs to `backend/` so `scripts/init_database.py`, `scripts/seed_database.py`, and `backend/app.py` always target the same `backend/expense_auditor.db`.
- Fixed `AuditResult` aggregation queries to filter by `AuditRun.is_latest.is_(True)`.

## 6. Frontend Issues Fixed
- Converted `postcss.config.js` to ESM `export default`.
- Added route-level `React.lazy` + `Suspense` and Vite `manualChunks`.

## 7. Backend Issues Fixed
- Fixed `current_claim_total` calculation in `policy_engine.py` prior to P12 monthly threshold check.
- Added SQLAlchemy eager loading (`joinedload`, `selectinload`) on claim/dashboard/report queries.

## 8. Performance Problems Identified
- Single 858.11 kB frontend JS bundle slowing initial page parse.
- Repeated disk reads of `city_tiers.json` during policy evaluation.
- N+1 SQLAlchemy relationship queries when serializing claims.

## 9. Performance Improvements Measured
- **Frontend initial JS entry chunk**: Reduced from **858.11 kB** (`251.68 kB` gzip) to **29.81 kB** (`9.16 kB` gzip), with zero Vite chunk-size warnings.
- **Flask `create_app()` startup**: **16.57 ms** (EasyOCR models are lazy-loaded only when image/scanned-PDF OCR runs).
- **Measured live API response times**:
  - `GET /api/dashboard/summary`: **36.2 ms**
  - `GET /api/dashboard/charts`: **8.37 ms**
  - `GET /api/dashboard/recent-claims`: **18.64 ms**
  - `GET /api/claims`: **29.45 ms**
  - `GET /api/policies`: **5.56 ms**
  - PDF upload + extraction: **33.94 ms**

## 10. Results of All 10 Testing Rounds
- **Round 1 (Python syntax, imports & dependencies)**: `py_compile` + `scripts/verify_environment.py` — **PASSED** (14/14 packages verified).
- **Round 2 (Database init, tables & connectivity)**: `scripts/init_database.py` — **PASSED** (15 tables created in `backend/expense_auditor.db`).
- **Round 3 (Dataset inspection & seeding)**: `scripts/seed_database.py` — **PASSED** (30 employees, 5 trips/projects, 12 policies `P1`–`P12`, 4 synthetic demo claims).
- **Round 4 (Backend API endpoints)**: `scripts/run_10_round_audit.py` + `test_api_and_reports.py` — **PASSED**.
- **Round 5 (Frontend install & production build)**: `npm run build` — **PASSED** (`✓ built in 33.67s`).
- **Round 6 (Frontend/backend integration & CORS)**: Verified `Access-Control-Allow-Origin: http://localhost:5173` on live server — **PASSED**.
- **Round 7 (Upload validation, PDF & image processing)**: Rejected 0-byte and `.exe` uploads (`400`), accepted & extracted PDF and PNG receipts (`201`/`200`) — **PASSED**.
- **Round 8 (AI extraction, validation & Groq fallback)**: Verified `ReceiptExtractionSchema` validation, amount-in-words mismatch flagging, and graceful fallback when `GROQ_API_KEY` is unset — **PASSED**.
- **Round 9 (Policy engine, duplicates, approvals & reports)**: Verified `P1`–`P12`, dynamic rule creation/re-audit, SHA-256/bill duplicate detection, Manager/Finance Head approval gating, and CSV/PDF exports — **PASSED**.
- **Round 10 (End-to-end regression suite)**: `pytest -v` — **11 passed, 0 failed** in `8.90s`.

## 11. Test Summary
- **Pytest suite**: **11 passed, 0 failed**.
- **Live 10-round script (`scripts/run_10_round_audit.py`)**: **All checks passed**.
- **Frontend Vite production build**: **Passed (0 errors, 0 chunk warnings)**.

## 12. Remaining Limitations
- `GROQ_API_KEY` is not set in `backend/.env` in this environment, so live LLM calls use the deterministic fallback parser until a valid `GROQ_API_KEY` is added to `backend/.env`.

## 13. Exact Commands to Start the Application
```powershell
# Terminal 1 — Backend (http://127.0.0.1:5000)
cd "c:\Users\jonna\OneDrive\Desktop\ai claim\backend"
python app.py

# Terminal 2 — Frontend (http://localhost:5173)
cd "c:\Users\jonna\OneDrive\Desktop\ai claim\frontend"
npm run dev
```
