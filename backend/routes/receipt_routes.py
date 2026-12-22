import logging
import os
import time
import traceback
from datetime import date
from decimal import Decimal
from pathlib import Path
from flask import Blueprint, g, jsonify, request, send_file

from database import SessionLocal
from middleware.auth import can_access_receipt, is_finance_user, require_auth
from models import Claim, ExpenseLineItem, Receipt, ReceiptCorrection, ReceiptExtraction
from routes.serializers import serialize_receipt
from services.file_service import save_uploaded_file
from services.ocr_service import extract_text_from_receipt
from services.policy_engine import run_claim_audit
from services.receipt_extractor import extract_structured_receipt
from services.receipt_validator import validate_extraction
from services.translation_service import translate_receipt_text

logger = logging.getLogger(__name__)

receipt_bp = Blueprint("receipts", __name__, url_prefix="/api/receipts")


def _is_dev() -> bool:
    return os.environ.get("FLASK_ENV", "development").lower() != "production"


def _run_receipt_extraction_pipeline(
    db,
    rec: Receipt,
    lang_hint: str = "auto",
    employee_note: str | None = None,
    translate: bool = True,
    force_ocr: bool = False,
) -> tuple[bool, str | None]:
    """
    Execute OCR -> Language/Translation -> Groq/Fallback extraction -> Pydantic validation -> DB persist.
    Logs structured stage diagnostics (never API keys or raw receipt content).
    Returns (success, error_message).
    """
    pipeline_t0 = time.perf_counter()
    rec.ocr_status = "Processing"
    rec.processing_error = None
    db.commit()

    try:
        # Stage 1: OCR / PDF text extraction (reuse saved OCR text on retry unless force_ocr=True)
        if not force_ocr and rec.normalized_ocr_text and rec.normalized_ocr_text.strip():
            logger.info("receipt_id=%s stage=ocr status=reused chars=%d", rec.id, len(rec.normalized_ocr_text))
            ocr_conf = rec.language_confidence
        else:
            t_ocr = time.perf_counter()
            logger.info("receipt_id=%s stage=ocr status=start file_type=%s lang_hint=%s", rec.id, rec.file_type, lang_hint)
            ocr_res = extract_text_from_receipt(Path(rec.file_path), rec.file_type, lang_hint=lang_hint)
            rec.original_ocr_text = ocr_res["original_ocr_text"]
            rec.normalized_ocr_text = ocr_res["normalized_ocr_text"]
            rec.detected_language = ocr_res["detected_language"]
            rec.language_confidence = ocr_res["language_confidence"]
            ocr_conf = ocr_res.get("ocr_confidence") or ocr_res.get("language_confidence")
            db.commit()
            logger.info(
                "receipt_id=%s stage=ocr status=ok method=%s lang=%s duration_ms=%.1f",
                rec.id,
                ocr_res.get("method"),
                rec.detected_language,
                (time.perf_counter() - t_ocr) * 1000,
            )

        # Stage 2: Optional regional language translation
        translated_text = rec.translated_text
        if translate and not translated_text:
            t_tr = time.perf_counter()
            translated_text, _note = translate_receipt_text(rec.normalized_ocr_text, rec.detected_language or "Unknown")
            rec.translated_text = translated_text
            logger.info(
                "receipt_id=%s stage=translation status=done translated=%s duration_ms=%.1f",
                rec.id,
                bool(translated_text),
                (time.perf_counter() - t_tr) * 1000,
            )

        # Stage 3: Structured extraction (Groq + LangChain with deterministic fallback)
        t_ext = time.perf_counter()
        structured, source = extract_structured_receipt(
            rec.normalized_ocr_text,
            translated_text=translated_text,
            employee_note=employee_note,
            ocr_confidence=ocr_conf,
            receipt_id=rec.id,
        )
        logger.info(
            "receipt_id=%s stage=structured_extraction status=ok source=%s duration_ms=%.1f",
            rec.id,
            source,
            (time.perf_counter() - t_ext) * 1000,
        )

        # Stage 4: Validation
        validation = validate_extraction(structured)

        parsed_date = None
        if structured.receipt_date:
            try:
                parsed_date = date.fromisoformat(structured.receipt_date)
            except Exception:
                parsed_date = None

        # Stage 5: Database persistence
        t_db = time.perf_counter()
        ext_record = ReceiptExtraction(
            receipt_id=rec.id,
            extraction_type="original",
            vendor_name=structured.vendor_name,
            bill_number=structured.bill_number,
            receipt_date=parsed_date,
            receipt_time=structured.receipt_time,
            total_amount=structured.total_amount,
            amount_before_gst=structured.amount_before_gst,
            gst_amount=structured.gst_amount,
            currency=structured.currency or "INR",
            expense_category=structured.expense_category,
            payment_method=structured.payment_method,
            employee_name=structured.employee_name,
            company_gstin=structured.company_gstin,
            vendor_gstin=structured.vendor_gstin,
            city=structured.city,
            hotel_name=structured.hotel_name,
            num_nights=structured.num_nights,
            breakfast_included=structured.breakfast_included,
            attendees=structured.attendees,
            flight_class=structured.flight_class,
            train_class=structured.train_class,
            prior_approval_ref=structured.prior_approval_ref,
            amount_in_words=structured.amount_in_words,
            business_purpose=structured.business_purpose,
            raw_json=structured.model_dump(mode="json"),
            missing_fields_json=validation["missing_fields"],
            warnings_json=validation["warnings"],
            extraction_confidence=structured.extraction_confidence,
            extraction_source=source,
        )
        db.add(ext_record)
        rec.ocr_status = "Completed"
        rec.processing_error = None
        db.commit()
        db.refresh(rec)
        logger.info(
            "receipt_id=%s stage=db_persist status=ok duration_ms=%.1f total_ms=%.1f",
            rec.id,
            (time.perf_counter() - t_db) * 1000,
            (time.perf_counter() - pipeline_t0) * 1000,
        )
        return True, None
    except Exception as exc:
        db.rollback()
        err_msg = str(exc) or f"{type(exc).__name__} during receipt extraction."
        logger.error(
            "receipt_id=%s stage=pipeline status=failed error_type=%s duration_ms=%.1f",
            rec.id,
            type(exc).__name__,
            (time.perf_counter() - pipeline_t0) * 1000,
        )
        if _is_dev():
            logger.debug("receipt_id=%s traceback:\n%s", rec.id, traceback.format_exc())
        try:
            rec_row = db.query(Receipt).filter(Receipt.id == rec.id).first()
            if rec_row:
                rec_row.ocr_status = "Failed"
                rec_row.processing_error = err_msg[:500]
                db.commit()
                db.refresh(rec_row)
        except Exception:
            db.rollback()
        return False, err_msg


@receipt_bp.route("", methods=["GET"])
@require_auth
def list_receipts():
    db = SessionLocal()
    try:
        q = db.query(Receipt)
        if not is_finance_user():
            emp_id = getattr(g, "current_employee_id", "")
            q = q.outerjoin(Claim, Receipt.claim_id == Claim.id).filter(
                (Claim.employee_id == emp_id) | (Receipt.claim_id.is_(None))
            )
        rows = q.order_by(Receipt.id.desc()).limit(100).all()
        return jsonify({"receipts": [serialize_receipt(r) for r in rows]})
    finally:
        db.close()


@receipt_bp.route("/upload", methods=["POST"])
@require_auth
def upload_receipts():
    t_req = time.perf_counter()
    if "files" not in request.files and "file" not in request.files:
        return jsonify({"error": "No file part in request."}), 400

    files = request.files.getlist("files") or request.files.getlist("file")
    claim_id = request.form.get("claim_id", type=int)
    lang_hint = request.form.get("lang_hint", "auto")
    employee_note = request.form.get("employee_note") or None
    raw_auto = request.form.get("auto_extract", request.args.get("auto_extract", "true")).lower()
    auto_extract = raw_auto not in ("0", "false", "no")

    db = SessionLocal()
    try:
        uploaded = []
        errors = []
        for f in files:
            try:
                t_save = time.perf_counter()
                unique_name, orig_name, dest_path, ext, file_size, sha256, phash = save_uploaded_file(f)
                rec = Receipt(
                    claim_id=claim_id,
                    filename=unique_name,
                    original_filename=orig_name,
                    file_path=str(dest_path),
                    file_type=ext,
                    file_size=file_size,
                    sha256_hash=sha256,
                    phash=phash,
                    ocr_status="Uploaded",
                )
                db.add(rec)
                db.commit()
                db.refresh(rec)
                logger.info(
                    "receipt_id=%s stage=upload_saved status=ok file_type=%s size=%d duration_ms=%.1f",
                    rec.id,
                    ext,
                    file_size,
                    (time.perf_counter() - t_save) * 1000,
                )

                if auto_extract:
                    ok, ext_err = _run_receipt_extraction_pipeline(
                        db,
                        rec,
                        lang_hint=lang_hint,
                        employee_note=employee_note,
                        translate=True,
                        force_ocr=False,
                    )
                    if not ok:
                        errors.append({"filename": orig_name, "receipt_id": rec.id, "error": ext_err})
                    rec = db.query(Receipt).filter(Receipt.id == rec.id).first()

                uploaded.append(serialize_receipt(rec))
            except Exception as exc:
                db.rollback()
                logger.error("stage=upload_file status=failed error_type=%s", type(exc).__name__)
                if _is_dev():
                    logger.debug("upload_file traceback:\n%s", traceback.format_exc())
                errors.append({"filename": getattr(f, "filename", "unknown"), "error": str(exc)})

        if not uploaded and errors:
            return jsonify({"error": errors[0]["error"], "errors": errors}), 400
        logger.info(
            "stage=upload_request status=ok count=%d auto_extract=%s duration_ms=%.1f",
            len(uploaded),
            auto_extract,
            (time.perf_counter() - t_req) * 1000,
        )
        return jsonify({"receipts": uploaded, "errors": errors}), 201
    except Exception:
        db.rollback()
        if _is_dev():
            logger.error("upload_request traceback:\n%s", traceback.format_exc())
        return jsonify({"error": "Failed to process receipt upload."}), 500
    finally:
        db.close()


@receipt_bp.route("/<int:receipt_id>/extract", methods=["POST"])
@require_auth
def extract_receipt(receipt_id: int):
    db = SessionLocal()
    try:
        rec = db.query(Receipt).filter(Receipt.id == receipt_id).first()
        if not rec:
            return jsonify({"error": "Receipt not found."}), 404
        if not can_access_receipt(db, rec):
            return jsonify({"error": "Access denied."}), 403

        body = request.get_json(silent=True) or {}
        lang_hint = body.get("lang_hint", "auto")
        employee_note = body.get("employee_note")
        translate = bool(body.get("translate", True))
        force_ocr = bool(body.get("force_ocr", False))

        ok, err_msg = _run_receipt_extraction_pipeline(
            db,
            rec,
            lang_hint=lang_hint,
            employee_note=employee_note,
            translate=translate,
            force_ocr=force_ocr,
        )
        rec = db.query(Receipt).filter(Receipt.id == receipt_id).first()
        if not ok:
            return jsonify({"error": err_msg, "receipt": serialize_receipt(rec)}), 422
        return jsonify({"receipt": serialize_receipt(rec)})
    finally:
        db.close()


@receipt_bp.route("/<int:receipt_id>", methods=["GET"])
@require_auth
def get_receipt(receipt_id: int):
    db = SessionLocal()
    try:
        rec = db.query(Receipt).filter(Receipt.id == receipt_id).first()
        if not rec:
            return jsonify({"error": "Receipt not found."}), 404
        if not can_access_receipt(db, rec):
            return jsonify({"error": "Access denied."}), 403
        return jsonify({"receipt": serialize_receipt(rec)})
    finally:
        db.close()


@receipt_bp.route("/<int:receipt_id>/file", methods=["GET"])
@require_auth
def serve_receipt_file(receipt_id: int):
    db = SessionLocal()
    try:
        rec = db.query(Receipt).filter(Receipt.id == receipt_id).first()
        if not rec:
            return jsonify({"error": "Receipt not found."}), 404
        if not can_access_receipt(db, rec):
            return jsonify({"error": "Access denied."}), 403
        p = Path(rec.file_path)
        if not p.exists():
            return jsonify({"error": "File missing on disk."}), 404
        return send_file(str(p), download_name=rec.original_filename)
    finally:
        db.close()


@receipt_bp.route("/<int:receipt_id>/correct", methods=["PUT"])
@require_auth
def correct_receipt(receipt_id: int):
    db = SessionLocal()
    try:
        rec = db.query(Receipt).filter(Receipt.id == receipt_id).first()
        if not rec:
            return jsonify({"error": "Receipt not found."}), 404
        if not can_access_receipt(db, rec):
            return jsonify({"error": "Access denied."}), 403

        data = request.get_json(force=True) or {}
        raw_date = data.get("receipt_date") or data.get("expense_date")
        parsed_date = date.fromisoformat(raw_date) if raw_date else None

        def to_dec(v):
            if v is None or v == "":
                return None
            return Decimal(str(v)).quantize(Decimal("0.01"))

        raw_subtotal = data.get("amount_before_gst") if data.get("amount_before_gst") is not None else data.get("subtotal_before_gst")

        corr = ReceiptExtraction(
            receipt_id=rec.id,
            extraction_type="corrected",
            vendor_name=data.get("vendor_name"),
            bill_number=data.get("bill_number"),
            receipt_date=parsed_date,
            receipt_time=data.get("receipt_time"),
            total_amount=to_dec(data.get("total_amount")),
            amount_before_gst=to_dec(raw_subtotal),
            gst_amount=to_dec(data.get("gst_amount")),
            currency=data.get("currency", "INR"),
            expense_category=data.get("expense_category"),
            payment_method=data.get("payment_method"),
            employee_name=data.get("employee_name"),
            company_gstin=data.get("company_gstin"),
            vendor_gstin=data.get("vendor_gstin"),
            city=data.get("city"),
            hotel_name=data.get("hotel_name"),
            num_nights=int(data["num_nights"]) if data.get("num_nights") else None,
            breakfast_included=bool(data.get("breakfast_included", False)),
            attendees=data.get("attendees") or [],
            flight_class=data.get("flight_class"),
            train_class=data.get("train_class"),
            prior_approval_ref=data.get("prior_approval_ref"),
            amount_in_words=data.get("amount_in_words"),
            business_purpose=data.get("business_purpose"),
            missing_fields_json=[],
            warnings_json=[],
            extraction_source="manual",
        )
        db.add(corr)
        db.flush()

        # Record field-level correction audit history against latest previous extraction
        prev_ext = (
            db.query(ReceiptExtraction)
            .filter(ReceiptExtraction.receipt_id == rec.id, ReceiptExtraction.id != corr.id)
            .order_by(ReceiptExtraction.id.desc())
            .first()
        )
        tracked_fields = [
            "vendor_name", "bill_number", "receipt_date", "total_amount",
            "amount_before_gst", "gst_amount", "expense_category", "city",
            "company_gstin", "vendor_gstin", "payment_method",
        ]
        actor_name = getattr(g, "current_user_name", None) or "Employee"
        actor_uid = getattr(g, "current_user_id", None)
        reason = str(data.get("reason") or "").strip() or None
        for fname in tracked_fields:
            old_val = getattr(prev_ext, fname, None) if prev_ext else None
            new_val = getattr(corr, fname, None)
            if str(old_val or "") != str(new_val or ""):
                db.add(ReceiptCorrection(
                    receipt_id=rec.id,
                    field_name=fname,
                    previous_value=str(old_val) if old_val is not None else None,
                    new_value=str(new_val) if new_val is not None else None,
                    changed_by=actor_name,
                    changed_by_user_id=actor_uid,
                    reason=reason,
                ))

        # If linked to a claim, update matching line items and re-run audit
        if rec.claim_id:
            claim = db.query(Claim).filter(Claim.id == rec.claim_id).first()
            if claim:
                if corr.receipt_date:
                    claim.expense_date = corr.receipt_date
                if corr.city:
                    claim.city = corr.city
                if corr.expense_category:
                    claim.category = corr.expense_category
                if corr.total_amount is not None:
                    items = db.query(ExpenseLineItem).filter(ExpenseLineItem.receipt_id == rec.id).all()
                    if len(items) == 1:
                        items[0].total_amount = corr.total_amount
                        items[0].amount_before_gst = corr.amount_before_gst or corr.total_amount
                        items[0].gst_amount = corr.gst_amount or Decimal("0.00")
                        items[0].category = corr.expense_category or items[0].category
                        items[0].expense_date = corr.receipt_date or items[0].expense_date
                        items[0].city = corr.city or items[0].city
                db.commit()
                run_claim_audit(db, claim, actor="Human Correction")

        db.commit()
        db.refresh(rec)
        return jsonify({"receipt": serialize_receipt(rec)})
    except Exception as exc:
        db.rollback()
        return jsonify({"error": str(exc)}), 400
    finally:
        db.close()
