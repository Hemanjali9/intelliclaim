import re
from typing import Dict, Tuple


SCRIPT_RANGES = {
    "Telugu": (0x0C00, 0x0C7F),
    "Hindi": (0x0900, 0x097F),
    "Tamil": (0x0B80, 0x0BFF),
    "Kannada": (0x0C80, 0x0CFF),
}

LANG_CODE_MAP = {
    "English": "en",
    "Telugu": "te",
    "Hindi": "hi",
    "Tamil": "ta",
    "Kannada": "kn",
}


def detect_language(text: str) -> Tuple[str, float, Dict[str, int]]:
    """Detect primary/mixed language using Unicode script character counts."""
    if not text or not text.strip():
        return "Unknown", 0.0, {}

    counts: Dict[str, int] = {"English": 0, "Telugu": 0, "Hindi": 0, "Tamil": 0, "Kannada": 0}
    for ch in text:
        code = ord(ch)
        if (0x0041 <= code <= 0x005A) or (0x0061 <= code <= 0x007A):
            counts["English"] += 1
        else:
            for lang, (lo, hi) in SCRIPT_RANGES.items():
                if lo <= code <= hi:
                    counts[lang] += 1
                    break

    total_alpha = sum(counts.values())
    if total_alpha == 0:
        return "English", 0.5, counts

    active_langs = {k: v for k, v in counts.items() if v > 0}
    sorted_langs = sorted(active_langs.items(), key=lambda x: x[1], reverse=True)

    primary_lang, primary_count = sorted_langs[0]
    confidence = round(primary_count / total_alpha, 3)

    # Check if mixed language (e.g., English + Telugu or English + Hindi)
    significant = [k for k, v in sorted_langs if v / total_alpha >= 0.12]
    if len(significant) > 1:
        label = " + ".join(significant[:2])
        return label, confidence, counts

    return primary_lang, confidence, counts


def normalize_ocr_text(text: str) -> str:
    """Normalize whitespace and common OCR artifacts without altering numbers."""
    if not text:
        return ""
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    # Normalize common Rupee symbol OCR variants
    cleaned = cleaned.replace("Rs.", "₹").replace("Rs ", "₹").replace("INR ", "₹")
    return cleaned
