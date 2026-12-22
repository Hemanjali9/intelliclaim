from decimal import Decimal
import fitz
import pytest

from services.language_service import detect_language
from services.ocr_service import extract_text_from_receipt
from services.receipt_extractor import extract_structured_receipt
from services.receipt_validator import validate_extraction


def test_multilingual_script_detection():
    lang_en, _, _ = detect_language("Hotel Novotel Hyderabad Bill No 101 Total Rs 4500")
    assert lang_en == "English"

    lang_te, _, _ = detect_language("హోటల్ బిల్లు మొత్తం ₹1200 తేదీ 2026-12-15")
    assert "Telugu" in lang_te

    lang_hi, _, _ = detect_language("रसीद संख्या 442 कुल राशि ₹850 होटल")
    assert "Hindi" in lang_hi

    lang_ta, _, _ = detect_language("உணவு ரசீது மொத்தம் ₹600")
    assert "Tamil" in lang_ta

    lang_kn, _, _ = detect_language("ಹೋಟೆಲ್ ಬಿಲ್ ಒಟ್ಟು ₹950")
    assert "Kannada" in lang_kn

    lang_mix, _, _ = detect_language("Cab bill క్యాబ్ ఛార్జీలు Hyderabad ₹450")
    assert "+" in lang_mix


def test_pdf_text_extraction_and_corrupt_handling(tmp_path):
    pdf_path = tmp_path / "sample_receipt.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Paradise Hotel Hyderabad\nBill No: INV-551\nDate: 2026-12-15\nGST: 240.00\nTotal Amount: 2240.00")
    doc.save(str(pdf_path))
    doc.close()

    res = extract_text_from_receipt(pdf_path, "pdf")
    assert "Paradise Hotel" in res["original_ocr_text"]

    structured, source = extract_structured_receipt(res["normalized_ocr_text"])
    assert structured.bill_number == "INV-551"
    assert structured.total_amount == Decimal("2240.00")
    assert source in ("groq", "fallback")

    # Blank / corrupt PDF fails gracefully
    bad_pdf = tmp_path / "bad.pdf"
    bad_pdf.write_bytes(b"not a pdf")
    with pytest.raises(Exception):
        extract_text_from_receipt(bad_pdf, "pdf")


def test_amount_in_words_mismatch_flagging():
    from schemas.receipt_schema import ReceiptExtractionSchema
    ext = ReceiptExtractionSchema(
        vendor_name="Test Hotel",
        bill_number="B1",
        receipt_date="2026-12-15",
        total_amount=Decimal("5000.00"),
        amount_in_words="Four Thousand Rupees Only",
    )
    val = validate_extraction(ext)
    assert any("mismatch" in w.lower() for w in val["warnings"])
