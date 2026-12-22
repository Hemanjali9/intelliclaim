import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import fitz
import numpy as np
from PIL import Image

from services.file_service import preprocess_image_for_ocr
from services.language_service import detect_language, normalize_ocr_text

logger = logging.getLogger(__name__)

# EasyOCR reader cache keyed by tuple of language codes.
# Note: EasyOCR supports pairing 'en' with one regional Indic script at a time
# (e.g. ['en', 'te'], ['en', 'hi'], ['en', 'ta'], ['en', 'kn']).
_READER_CACHE: Dict[Tuple[str, ...], object] = {}

SUPPORTED_EASYOCR_PAIRS = {
    "en": ("en",),
    "te": ("en", "te"),
    "hi": ("en", "hi"),
    "ta": ("en", "ta"),
    "kn": ("en", "kn"),
}


def get_easyocr_reader(lang_hint: str = "en"):
    import easyocr

    langs = SUPPORTED_EASYOCR_PAIRS.get(lang_hint, ("en",))
    if langs not in _READER_CACHE:
        logger.info("Initializing EasyOCR reader for %s", langs)
        _READER_CACHE[langs] = easyocr.Reader(list(langs), gpu=False, verbose=False)
    return _READER_CACHE[langs]


def _run_easyocr_on_array(img_array: np.ndarray, lang_hint: str = "en") -> Tuple[str, float]:
    reader = get_easyocr_reader(lang_hint)
    results = reader.readtext(img_array, detail=1, paragraph=False)
    if not results:
        return "", 0.0
    texts: List[str] = []
    confs: List[float] = []
    for _bbox, text, conf in results:
        if text and text.strip():
            texts.append(text.strip())
            confs.append(float(conf))
    joined = "\n".join(texts)
    avg_conf = round(sum(confs) / len(confs), 3) if confs else 0.0
    return joined, avg_conf


def extract_text_from_pdf(pdf_path: Path, lang_hint: str = "en") -> Tuple[str, float, str]:
    """Extract text from text-based or scanned PDF using PyMuPDF + EasyOCR fallback."""
    doc = fitz.open(str(pdf_path))
    if len(doc) == 0:
        doc.close()
        raise ValueError("PDF has no pages.")

    all_pages_text: List[str] = []
    page_confs: List[float] = []
    method = "pymupdf_text"

    for page in doc:
        text = page.get_text("text").strip()
        if len(text) >= 25:
            all_pages_text.append(text)
            page_confs.append(0.98)
        else:
            # Scanned or image-only PDF page -> render and run EasyOCR
            method = "pymupdf_ocr"
            pix = page.get_pixmap(dpi=220)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            img_np = np.array(img)
            ocr_text, conf = _run_easyocr_on_array(img_np, lang_hint=lang_hint)
            if ocr_text:
                all_pages_text.append(ocr_text)
                page_confs.append(conf)

    doc.close()
    combined = "\n\n".join(all_pages_text).strip()
    if not combined:
        raise ValueError("Blank or unreadable PDF: no text or OCR content could be extracted.")
    avg_conf = round(sum(page_confs) / len(page_confs), 3) if page_confs else 0.0
    return combined, avg_conf, method


def extract_text_from_receipt(
    file_path: Path, file_type: str, lang_hint: str = "auto"
) -> Dict[str, object]:
    """Run OCR/PDF extraction, language detection, and text normalization."""
    hint = "en" if lang_hint in ("auto", "", None) else lang_hint
    if hint not in SUPPORTED_EASYOCR_PAIRS:
        hint = "en"

    if file_type == "pdf":
        raw_text, ocr_conf, method = extract_text_from_pdf(file_path, lang_hint=hint)
    else:
        processed_img = preprocess_image_for_ocr(file_path)
        raw_text, ocr_conf = _run_easyocr_on_array(processed_img, lang_hint=hint)
        method = "easyocr"

    if not raw_text or not raw_text.strip():
        raise ValueError("OCR could not detect readable text on this receipt. Please retry or enter details manually.")

    detected_lang, lang_conf, script_counts = detect_language(raw_text)
    normalized = normalize_ocr_text(raw_text)

    return {
        "original_ocr_text": raw_text,
        "normalized_ocr_text": normalized,
        "detected_language": detected_lang,
        "language_confidence": lang_conf if lang_conf > 0 else ocr_conf,
        "ocr_confidence": ocr_conf,
        "method": method,
        "script_counts": script_counts,
    }
