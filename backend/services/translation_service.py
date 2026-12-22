import logging
from typing import Optional, Tuple

from config import Config

logger = logging.getLogger(__name__)


def translate_receipt_text(text: str, detected_language: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Optionally translate regional/mixed-language receipt text to English for finance review.
    Preserves vendor names, employee names, bill numbers, GSTIN, dates, amounts, and currency.
    Returns (translated_text, note_or_error).
    """
    if not text or not text.strip():
        return None, "No text to translate."
    if detected_language in ("English", "Unknown"):
        return None, None

    api_key = Config.GROQ_API_KEY
    if not api_key or api_key == "your_groq_api_key_here":
        return None, "Groq API key not configured; original regional text preserved."

    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import HumanMessage, SystemMessage

        llm = ChatGroq(
            api_key=api_key,
            model=Config.GROQ_MODEL,
            temperature=0.0,
            timeout=25,
        )
        system_prompt = (
            "You are a financial document translator. Translate the following receipt text "
            "from regional/mixed Indian languages into clear English.\n"
            "STRICT RULES:\n"
            "1. NEVER alter, round, or convert any numbers, amounts, dates, bill numbers, GSTINs, or currency symbols.\n"
            "2. Preserve vendor names and employee names accurately.\n"
            "3. If a word is ambiguous, keep the original word in parentheses.\n"
            "4. Output only the translated text."
        )
        resp = llm.invoke([
            SystemMessage(content=system_prompt),
            HumanMessage(content=text),
        ])
        translated = (resp.content or "").strip()
        return (translated if translated else None), None
    except Exception as exc:
        logger.warning("Translation failed: %s", exc)
        return None, f"Translation unavailable ({exc}); original text preserved."
