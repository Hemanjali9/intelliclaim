# Architecture Overview

## Modular Monolithic Design

1. **React + Vite Frontend (`frontend/`)**:
   - Uses `LanguageContext` (`en`, `te`, `hi`) for instant UI localization without mutating backend records.
   - Communicates exclusively via Axios (`src/services/`) with the Flask REST API.
2. **Flask REST API (`backend/routes/`)**:
   - Validates payloads with Pydantic schemas (`backend/schemas/`).
   - Persists all state in SQLite (`backend/models.py`) across 15 relational tables.
3. **Receipt Processing Pipeline (`backend/services/`)**:
   - `file_service.py`: Validates format/size/integrity, computes SHA-256 and perceptual `phash`, preprocesses images with Pillow + OpenCV (EXIF orientation, resizing, CLAHE contrast, denoising).
   - `ocr_service.py`: Extracts text from PDFs via PyMuPDF (with EasyOCR fallback on scanned pages) and from images via cached EasyOCR readers (`en`, `en+te`, `en+hi`, `en+ta`, `en+kn`).
   - `language_service.py` & `translation_service.py`: Detects Unicode scripts and optionally translates regional text via Groq while preserving numbers, dates, GSTIN, and bill numbers.
   - `receipt_extractor.py` & `receipt_validator.py`: Uses `ChatGroq.with_structured_output(ReceiptExtractionSchema)` (with deterministic regex fallback when offline) and flags missing fields, GST mismatches, and amount-in-words contradictions.
4. **Deterministic Policy & Duplicate Engines**:
   - `duplicate_checker.py`: Checks historical receipts via SHA-256, pHash distance, bill number, and vendor/date/amount.
   - `aggregation_service.py`: Aggregates daily meals/travel, monthly no-receipt expenses, and monthly employee totals across claims.
   - `policy_engine.py` & `dynamic_rule_engine.py`: Evaluates P1–P12 and user-created dynamic rules using Python `Decimal` arithmetic with strict outcome precedence (`Not Reimbursable` > `Possible Duplicate` > `Needs Info` > `Over Limit` > `Within Policy`).
