import json
import logging
import os
import re
import time
from decimal import Decimal
from typing import List, Optional, Tuple

from config import Config
from schemas.receipt_schema import ExtractedLineItem, ReceiptExtractionSchema

logger = logging.getLogger(__name__)

_SKIP_VENDOR_PATTERNS = re.compile(
    r"^(paid|unpaid|void|cancelled|canceled|original|duplicate|triplicate|copy|"
    r"tax\s*invoice|invoice|invoice\s*no\.?|bill|bill\s*no\.?|receipt|cash\s*memo|"
    r"estimate|quotation|customer\s*copy|merchant\s*copy|thank\s*you.*|welcome.*|"
    r"date.*|gstin.*|token.*|phone.*|tel.*|mob.*|email.*|www\..*)$",
    re.IGNORECASE,
)

_KNOWN_CITIES = [
    "Hyderabad", "Bengaluru", "Bangalore", "Mumbai", "New Delhi", "Delhi",
    "Chennai", "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Kochi", "Cochin",
    "Noida", "Gurugram", "Gurgaon", "Visakhapatnam", "Vizag", "Vijayawada",
    "Trichy", "Tiruchirappalli", "Coimbatore", "Madurai", "Nagpur", "Indore",
    "Bhopal", "Lucknow", "Chandigarh", "Surat", "Vadodara", "Mysuru", "Mysore",
    "Thiruvananthapuram", "Bhubaneswar", "Guwahati", "Patna", "Ranchi",
]

_MONTH_MAP = {
    "jan": "01", "feb": "02", "mar": "03", "apr": "04", "may": "05", "jun": "06",
    "jul": "07", "aug": "08", "sep": "09", "oct": "10", "nov": "11", "dec": "12",
}


def _parse_amount(val_str: str) -> Optional[Decimal]:
    if not val_str:
        return None
    s = val_str.strip()
    # Handle OCR European-style decimal comma like "800,00"
    if re.match(r"^\d+,\d{2}$", s):
        s = s.replace(",", ".")
    else:
        s = s.replace(",", "")
    cleaned = re.sub(r"[^\d.]", "", s)
    if not cleaned or cleaned.count(".") > 1:
        return None
    try:
        val = Decimal(cleaned).quantize(Decimal("0.01"))
        return val if val >= Decimal("0.00") else None
    except Exception:
        return None


def _pick_vendor_name(lines: List[str]) -> Optional[str]:
    """Skip stamps, labels, numbers, and pick the most plausible merchant line."""
    for line in lines[:8]:
        cleaned = line.strip(" :|-_#.,")
        if len(cleaned) < 3:
            continue
        if _SKIP_VENDOR_PATTERNS.match(cleaned):
            continue
        # Skip lines that are mostly digits/symbols (e.g. dates, amounts, invoice codes)
        alpha_count = sum(1 for c in cleaned if c.isalpha())
        if alpha_count < 3 or alpha_count / max(1, len(cleaned)) < 0.45:
            continue
        if re.search(r"(?:invoice\s*no|bill\s*no|receipt\s*no|gstin|date|token\s*no)", cleaned, re.IGNORECASE):
            continue
        return cleaned[:120]
    return None


def _extract_labeled_amount(lines: List[str], label_regex: str) -> Optional[Decimal]:
    """Extract an amount matching a label on the same line OR the next non-empty line."""
    pat = re.compile(label_regex, re.IGNORECASE)
    amt_pat = re.compile(r"(?:₹|Rs\.?|INR|[{(\[]|\s|^)\s*([\d,]+(?:\.\d{1,2})?)\s*$", re.IGNORECASE)
    for i, line in enumerate(lines):
        m = pat.search(line)
        if not m:
            continue
        tail = line[m.end():].strip()
        # Strip optional percentage like "(5%)" or "@ 2.5 % :"
        tail = re.sub(r"^[@\s]*\(?\d+(?:\.\d+)?\s*%\)?\s*[:\-]?\s*", "", tail)
        m_amt = re.search(r"([\d,]+(?:[.,]\d{2})?)", tail)
        if m_amt and "%" not in m_amt.group(0):
            parsed = _parse_amount(m_amt.group(1))
            if parsed is not None:
                return parsed
        # Look ahead 1-2 lines when OCR splits label and value
        for j in range(i + 1, min(i + 3, len(lines))):
            nxt = lines[j].strip()
            if nxt.endswith("%") or re.match(r"^@?\s*\d+(?:\.\d+)?\s*%\s*[:;]?$", nxt):
                continue
            m_nxt = amt_pat.search(nxt) or re.match(r"^[{(\[₹]?\s*([\d,]+(?:[.,]\d{2})?)\s*$", nxt)
            if m_nxt:
                parsed = _parse_amount(m_nxt.group(1))
                if parsed is not None:
                    return parsed
            break
    return None


def _extract_date(ocr_text: str) -> Optional[str]:
    # ISO YYYY-MM-DD
    m = re.search(r"\b(\d{4})[-/](\d{1,2})[-/](\d{1,2})\b", ocr_text)
    if m:
        y, mo, d = m.groups()
        if 1 <= int(mo) <= 12 and 1 <= int(d) <= 31:
            return f"{y}-{mo.zfill(2)}-{d.zfill(2)}"

    # DD/MM/YYYY or DD-MM-YY
    m = re.search(r"\b(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})\b", ocr_text)
    if m:
        d, mo, y = m.groups()
        if len(y) == 2:
            y = "20" + y
        if 1 <= int(mo) <= 12 and 1 <= int(d) <= 31:
            return f"{y}-{mo.zfill(2)}-{d.zfill(2)}"

    # DD MMM YYYY (e.g., 18 Dec 2026)
    m = re.search(r"\b(\d{1,2})\s+([A-Za-z]{3,9})\.?\s+(\d{4})\b", ocr_text)
    if m:
        d, mon, y = m.groups()
        mo = _MONTH_MAP.get(mon[:3].lower())
        if mo and 1 <= int(d) <= 31:
            return f"{y}-{mo}-{d.zfill(2)}"
    return None


def _extract_city(ocr_text: str) -> Optional[str]:
    lower = ocr_text.lower()
    for city in _KNOWN_CITIES:
        if re.search(rf"\b{re.escape(city.lower())}\b", lower):
            if city == "Bangalore":
                return "Bengaluru"
            if city == "Gurgaon":
                return "Gurugram"
            if city == "Vizag":
                return "Visakhapatnam"
            return city
    return None


def _extract_payment_method(ocr_text: str) -> Optional[str]:
    lower = ocr_text.lower()
    if "upi" in lower or "gpay" in lower or "phonepe" in lower or "paytm" in lower:
        return "UPI"
    if "credit card" in lower:
        return "Credit Card"
    if "debit card" in lower:
        return "Debit Card"
    if re.search(r"\bcard\b|\bvisa\b|\bmastercard\b|\brupay\b", lower):
        return "Card"
    if re.search(r"\bnet\s*banking\b|\bneft\b|\brtgs\b|\bimps\b", lower):
        return "Bank Transfer"
    if re.search(r"\bcash\b", lower):
        return "Cash"
    return None


def _extract_amount_in_words(lines: List[str]) -> Optional[str]:
    for line in lines:
        if re.search(r"\b(rupees|inr)\b.*\b(only|paise|hundred|thousand|lakh)\b", line, re.IGNORECASE):
            return line.strip()[:250]
    return None


def classify_groq_error(exc: Exception) -> Tuple[str, str]:
    """
    Classify a Groq / LangChain exception into a safe error category and message.
    Never includes API keys, headers, or raw receipt content.
    """
    err_name = type(exc).__name__
    msg = str(exc).lower()

    if "authentication" in err_name.lower() or "401" in msg or "invalid api key" in msg or "invalid_api_key" in msg:
        return "invalid_api_key", "Groq rejected the API key (HTTP 401). Check GROQ_API_KEY in backend/.env."
    if "model_not_found" in msg or "decommissioned" in msg or "does not exist" in msg or ("404" in msg and "model" in msg):
        return "unsupported_model", f"Configured GROQ_MODEL ('{Config.GROQ_MODEL}') is not supported or unavailable."
    if "ratelimit" in err_name.lower() or "rate_limit" in msg or "429" in msg:
        return "rate_limit", "Groq API rate limit or quota exceeded (HTTP 429). Retry shortly."
    if "timeout" in err_name.lower() or "timed out" in msg:
        return "timeout", "Groq API request timed out after 30s. Retry extraction."
    if "connection" in err_name.lower() or "network" in msg or "dns" in msg or "getaddrinfo" in msg:
        return "network_error", "Network connection to Groq API failed. Check internet/firewall access."
    if "validationerror" in err_name.lower() or "jsondecodeerror" in err_name.lower() or "valid json" in msg:
        return "invalid_response", "Groq returned a response that could not be parsed into the receipt schema."
    if "quota" in msg or "insufficient" in msg or "billing" in msg:
        return "insufficient_quota", "Groq API account has insufficient quota or credits."
    return "api_error", f"Groq API call failed ({err_name}). Check server logs for details."


def _heuristic_extract(
    ocr_text: str,
    employee_note: Optional[str] = None,
    ocr_confidence: Optional[float] = None,
    fallback_reason: Optional[str] = None,
) -> ReceiptExtractionSchema:
    """
    Deterministic fallback extractor when Groq API is unavailable or fails.
    Never invents missing fields; flags missing mandatory fields clearly.
    """
    lines = [l.strip() for l in ocr_text.splitlines() if l.strip()]
    vendor_name = _pick_vendor_name(lines)

    # Bill / Invoice number (supports double colons like "Bill No:: 144392" or next-line value,
    # requires explicit No/#/Number/: delimiter and at least one digit so headers like "TAX INVOICE\nVendor" never match)
    bill_number = None
    for m in re.finditer(
        r"\b(?:Bill|Inv(?:oice)?|Receipt|Txn)\s*(?:(?:No\.?|#|Number)\s*[:\-=\s]+|[:\-=]+\s*)([A-Za-z0-9][A-Za-z0-9\-\/]{1,29})",
        ocr_text,
        re.IGNORECASE,
    ):
        cand = m.group(1).strip(" :-=")
        if cand.lower() in ("no", "number", "date", "gst", "invoice", "bill", "total"):
            continue
        if any(ch.isdigit() for ch in cand):
            bill_number = cand
            break

    receipt_date = _extract_date(ocr_text)
    city = _extract_city(ocr_text)
    payment_method = _extract_payment_method(ocr_text)
    amount_in_words = _extract_amount_in_words(lines)

    gstin_matches = re.findall(r"\b(\d{2}[A-Z]{5}\d{4}[A-Z]\d[A-Z\d][A-Z\d])\b", ocr_text)
    vendor_gstin = gstin_matches[0] if gstin_matches else None
    company_gstin = gstin_matches[1] if len(gstin_matches) > 1 else None
    # If Meridian's GSTIN is the only one present, assign it to company_gstin
    if vendor_gstin == "36AAAAA0000A1Z5":
        company_gstin = vendor_gstin
        vendor_gstin = None

    total_amount = (
        _extract_labeled_amount(lines, r"(?:Grand\s*Total|Total\s*Amount|Net\s*Payable|Amount\s*Payable)\s*[:\-]?")
        or _extract_labeled_amount(lines, r"(?<!Sub\s)(?<!Sub-)\bTotal\b\s*[:\-]?")
    )
    subtotal_amount = _extract_labeled_amount(
        lines, r"(?:Sub\s*Total|Subtotal|Taxable\s*(?:Value|Amount)|Amount\s*before\s*(?:GST|Tax))\s*[:\-]?"
    )
    gst_amount = _extract_labeled_amount(
        lines, r"\b(?:Total\s*GST|GST|CGST\s*\+\s*SGST|Tax)\b\s*(?:@?\s*\d+(?:\.\d+)?\s*%)?\s*[:\-]?"
    )

    if subtotal_amount is None and total_amount is not None and gst_amount is not None and total_amount >= gst_amount:
        subtotal_amount = (total_amount - gst_amount).quantize(Decimal("0.01"))

    lower = (ocr_text + " " + (employee_note or "")).lower()
    category = "Other"
    if any(k in lower for k in ["hotel", "hostel", "lodge", "guest house", "homestay", "inn", "residency", "room", "nights", "check-in", "tariff", "హోటల్", "होटल"]):
        category = "Hotel"
    elif any(k in lower for k in ["client meal", "client dinner", "client lunch", "dinner with client", "lunch with client", "attendees"]):
        category = "Client Meals"
    elif any(k in lower for k in ["restaurant", "cafe", "tiffin", "biryani", "meals", "lunch", "dinner", "breakfast", "dosa", "idli", "vada", "thali", "paratha", "take away", "dine in", "coffee", "भोजन", "టిఫిన్", "భోజనం"]):
        category = "Meals"
    elif any(k in lower for k in ["uber", "ola", "rapido", "auto", "cab", "taxi", "metro", "ride", "कैब", "క్యాబ్"]):
        category = "Local Travel"
    elif any(k in lower for k in ["flight", "indigo", "air india", "vistara", "irctc", "train", "railway"]):
        category = "Intercity Travel"
    elif any(k in lower for k in ["laundry", "dry clean", "ironing"]):
        category = "Laundry"

    nights_match = re.search(r"(\d+)\s*(?:nights?|days?)", lower)
    num_nights = int(nights_match.group(1)) if nights_match and category == "Hotel" else None
    breakfast_included = "breakfast included" in lower or "incl. breakfast" in lower or "cpai" in lower

    prohibited_words = ["alcohol", "beer", "wine", "whisky", "vodka", "rum", "liquor", "tobacco", "cigarette", "minibar"]
    is_prohibited = any(w in lower for w in prohibited_words)

    line_items: List[ExtractedLineItem] = []
    if total_amount is not None:
        line_items.append(
            ExtractedLineItem(
                description=vendor_name or f"{category} expense",
                category="Not Reimbursable" if is_prohibited else category,
                quantity=1,
                unit_price=total_amount,
                amount_before_gst=subtotal_amount or total_amount,
                gst_amount=gst_amount or Decimal("0.00"),
                total_amount=total_amount,
                is_breakfast="breakfast" in lower and category == "Meals",
                is_prohibited=is_prohibited,
            )
        )

    missing_fields = []
    if not vendor_name:
        missing_fields.append("vendor_name")
    if not bill_number:
        missing_fields.append("bill_number")
    if not receipt_date:
        missing_fields.append("receipt_date")
    if total_amount is None:
        missing_fields.append("total_amount")

    warning_msg = (
        f"Fallback parser used (NOT AI extraction) — {fallback_reason}"
        if fallback_reason
        else "Fallback parser used (NOT AI extraction)."
    )

    return ReceiptExtractionSchema(
        vendor_name=vendor_name,
        bill_number=bill_number,
        receipt_date=receipt_date,
        total_amount=total_amount,
        amount_before_gst=subtotal_amount,
        gst_amount=gst_amount,
        currency="INR",
        expense_category=category,
        payment_method=payment_method,
        company_gstin=company_gstin,
        vendor_gstin=vendor_gstin,
        city=city,
        num_nights=num_nights,
        breakfast_included=breakfast_included,
        amount_in_words=amount_in_words,
        extraction_confidence=round(float(ocr_confidence), 3) if ocr_confidence is not None else 0.5,
        line_items=line_items,
        missing_fields=missing_fields,
        warnings=[warning_msg],
    )


def _extract_json_object(text: str) -> dict:
    """Safely extract the first JSON object from an LLM text response."""
    s = (text or "").strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?\s*", "", s, flags=re.IGNORECASE)
        s = re.sub(r"\s*```$", "", s)
    start = s.find("{")
    end = s.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("LLM response did not contain a valid JSON object.")
    return json.loads(s[start : end + 1])


def extract_structured_receipt(
    ocr_text: str,
    translated_text: Optional[str] = None,
    employee_note: Optional[str] = None,
    ocr_confidence: Optional[float] = None,
    receipt_id: Optional[int] = None,
) -> Tuple[ReceiptExtractionSchema, str]:
    """
    Extract structured receipt fields using LangChain + Groq with Pydantic validation.
    Falls back gracefully if Groq is not configured or fails.
    Returns (ReceiptExtractionSchema, source).
    """
    groq_ok, status_code, status_msg = Config.get_groq_key_status()
    if not groq_ok:
        logger.warning("receipt_id=%s stage=groq_extract status=skipped reason=%s", receipt_id, status_code)
        return _heuristic_extract(
            ocr_text,
            employee_note,
            ocr_confidence=ocr_confidence,
            fallback_reason=f"[{status_code}] {status_msg}",
        ), "fallback"

    api_key = (os.environ.get("GROQ_API_KEY") or Config.GROQ_API_KEY or "").strip()
    t0 = time.perf_counter()
    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import HumanMessage, SystemMessage

        llm = ChatGroq(
            api_key=api_key,
            model=Config.GROQ_MODEL,
            temperature=0.0,
            timeout=30,
        )
        structured_llm = llm.with_structured_output(ReceiptExtractionSchema)

        system_prompt = (
            "You are an expert multilingual Indian expense receipt extractor. "
            "Extract structured fields accurately from the OCR text (which may be in English, Telugu, Hindi, Tamil, Kannada, or mixed). "
            "RULES:\n"
            "1. DO NOT GUESS or fabricate missing amounts, dates, bill numbers, GSTIN, or business purpose. Use null for unknown fields.\n"
            "2. List any missing mandatory fields in `missing_fields`.\n"
            "3. Distinguish `vendor_gstin` (supplier/merchant GSTIN) from `company_gstin` (buyer/employer GSTIN) when labeled.\n"
            "4. Categorize into one of: Hotel, Meals, Client Meals, Local Travel, Intercity Travel, Laundry, Not Reimbursable, Other.\n"
            "5. Separate prohibited items (alcohol, tobacco, minibar, in-room entertainment, fines, personal purchases) into their own line items with `is_prohibited=true` and category `Not Reimbursable`.\n"
            "6. If hotel invoice includes breakfast, set `breakfast_included=true`.\n"
            "7. Extract `receipt_date` in YYYY-MM-DD format if present.\n"
            "8. Fix obvious OCR rupee-symbol artifacts (e.g. '7109.00' when line items sum to '109.00', or '{36.00' meaning '36.00') ONLY when mathematically proven by the receipt text, and add a warning explaining the correction."
        )

        content = f"OCR TEXT:\n{ocr_text}\n"
        if translated_text:
            content += f"\nTRANSLATED TEXT:\n{translated_text}\n"
        if employee_note:
            content += f"\nEMPLOYEE NOTE:\n{employee_note}\n"

        logger.info("receipt_id=%s stage=groq_extract status=start model=%s", receipt_id, Config.GROQ_MODEL)
        try:
            result = structured_llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=content),
            ])
            parsed = result if isinstance(result, ReceiptExtractionSchema) else ReceiptExtractionSchema.model_validate(result)
        except Exception as struct_exc:
            logger.warning(
                "receipt_id=%s stage=groq_structured_output status=retry_json error_type=%s",
                receipt_id,
                type(struct_exc).__name__,
            )
            raw_resp = llm.invoke([
                SystemMessage(content=system_prompt + "\nReturn ONLY a single valid JSON object matching the schema."),
                HumanMessage(content=content),
            ])
            parsed = ReceiptExtractionSchema.model_validate(_extract_json_object(getattr(raw_resp, "content", "")))

        if parsed.extraction_confidence is None and ocr_confidence is not None:
            parsed.extraction_confidence = round(float(ocr_confidence), 3)

        dur_ms = (time.perf_counter() - t0) * 1000
        logger.info("receipt_id=%s stage=groq_extract status=ok duration_ms=%.1f", receipt_id, dur_ms)
        return parsed, "groq"
    except Exception as exc:
        dur_ms = (time.perf_counter() - t0) * 1000
        err_code, err_msg = classify_groq_error(exc)
        logger.warning(
            "receipt_id=%s stage=groq_extract status=fallback duration_ms=%.1f error_category=%s error_type=%s",
            receipt_id,
            dur_ms,
            err_code,
            type(exc).__name__,
        )
        fallback = _heuristic_extract(
            ocr_text,
            employee_note,
            ocr_confidence=ocr_confidence,
            fallback_reason=f"[{err_code}] {err_msg}",
        )
        return fallback, "fallback"
