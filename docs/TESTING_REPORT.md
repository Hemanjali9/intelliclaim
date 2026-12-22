# Testing Report

## Automated Backend Suite (`pytest -v`)

Executed in `backend/` against isolated SQLite test databases seeded with all 30 Meridian Services employees, 5 trips/projects, and 12 policies (`P1`–`P12`):

- `tests/test_api_and_reports.py::test_full_api_and_finance_workflow` — **PASSED**
- `tests/test_duplicate_checker.py::test_duplicate_bill_and_sha256_detection` — **PASSED**
- `tests/test_dynamic_rules.py::test_dynamic_policy_modify_create_and_reaudit` — **PASSED**
- `tests/test_policy_engine.py::test_p1_submission_window_stale_and_valid` — **PASSED**
- `tests/test_policy_engine.py::test_p2_receipt_required_and_monthly_cap` — **PASSED**
- `tests/test_policy_engine.py::test_p3_hotel_tiers_and_gst_exclusion` — **PASSED**
- `tests/test_policy_engine.py::test_p4_meals_daily_aggregation_and_hotel_breakfast` — **PASSED**
- `tests/test_policy_engine.py::test_p5_p6_p7_p8_p9_p11_p12` — **PASSED**
- `tests/test_receipt_and_multilingual.py::test_multilingual_script_detection` — **PASSED**
- `tests/test_receipt_and_multilingual.py::test_pdf_text_extraction_and_corrupt_handling` — **PASSED**
- `tests/test_receipt_and_multilingual.py::test_amount_in_words_mismatch_flagging` — **PASSED**

**Result:** 11 passed in 8.17s.
