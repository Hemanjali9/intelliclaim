<<<<<<< HEAD
# Expense Claim Auditor — Meridian Services Pvt Ltd

AI-powered multilingual expense claim auditing and finance review platform built for **Track 3 AI Product Engineering**.

## Key Features

- **Multilingual Receipt & Note Processing**: Supports English, Telugu, Hindi, Tamil, Kannada, and mixed-language receipts using EasyOCR, PyMuPDF, Pillow/OpenCV preprocessing, Unicode script detection, and optional Groq translation.
- **Structured AI Extraction + Human Review**: LangChain + Groq (`llama-3.3-70b-versatile`) with Pydantic validation (`Decimal` monetary precision) and a deterministic fallback parser when offline. Human executives can review, correct, and re-audit any field.
- **Deterministic Policy Engine (P1–P12)**: Evaluates all 12 Meridian Services policies using Python `Decimal` arithmetic—including Tier 1/2/3 city normalization, GST-exclusive hotel limits, GST-inclusive daily meal/cab aggregations, hotel breakfast exclusion, monthly no-receipt caps, partial reimbursement, and ₹25,000/month Finance Head approval thresholds.
- **Dynamic Policy Management**: Edit existing policy limits, create new rules without modifying Python code, view version history, and re-audit all claims live.
- **Month-Wide Duplicate Detection**: Detects duplicates across all historical claims using SHA-256 exact file hashing, ImageHash perceptual hashing (`phash`), bill number matching, and vendor/date/amount matching.
- **Finance Review & Exports**: Approve (Manager, Finance Head, Final), Reject with reason, Request Information, Internal Notes, and live CSV & PDF exports via ReportLab.

## Technology Stack

- **Frontend**: React 18, Vite, Tailwind CSS, React Router, Axios, Framer Motion, Lucide React, Recharts
- **Backend**: Python, Flask, Flask-CORS, SQLAlchemy, SQLite, Pydantic
- **AI & OCR**: Groq API, LangChain (`langchain-groq`), EasyOCR, PyMuPDF, Pillow, OpenCV
- **Duplicates & Reports**: `hashlib` (SHA-256), `ImageHash`, Python `csv`, ReportLab
- **Testing**: Pytest, Flask test client, Vite production build

## Quick Start (Windows PowerShell)

### 1. Backend Setup
```powershell
cd backend
copy .env.example .env
# Optional: set GROQ_API_KEY in backend\.env for live Groq LLM extraction & translation
cd ..
python scripts/verify_environment.py
python scripts/seed_database.py
cd backend
python app.py
```
Backend runs on `http://127.0.0.1:5000`.

### 2. Frontend Setup
```powershell
cd frontend
npm install
npm run dev
```
Frontend runs on `http://localhost:5173`.

### 3. Run Automated Tests
```powershell
cd backend
pytest -v
```

## API Endpoints

- `GET /api/health`
- `GET /api/dashboard/summary`, `/api/dashboard/charts`, `/api/dashboard/recent-claims`
- `GET/POST /api/claims`, `GET/PUT/DELETE /api/claims/<id>`, `GET /api/claims/employees`
- `POST /api/receipts/upload`, `POST /api/receipts/<id>/extract`, `PUT /api/receipts/<id>/correct`
- `POST /api/claims/<id>/audit`, `/re-audit`, `GET /api/claims/<id>/audit-results`
- `POST /api/claims/<id>/approve`, `/reject`, `/request-info`, `/notes`
- `GET/POST /api/policies`, `PUT/DELETE /api/policies/<policy_id>`, `GET /api/policies/versions`, `POST /api/policies/reset`, `POST /api/policies/re-audit-all`
- `GET /api/reports/employees`, `/categories`, `/violations`, `/export/csv`, `/export/pdf`
- `GET/PUT /api/settings`
=======
# claim
>>>>>>> 0d1a3d33d7542d981d5e136e0da6d0603c727978
