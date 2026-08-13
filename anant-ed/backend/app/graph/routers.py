"""Intent resolution — hybrid, per 02-TRD §3.1.

A UI tap passes intent as a literal and is used verbatim: deterministic, free,
cannot misfire on stage. Only free text is classified, by keywords first (they
cover the six intents well for classroom phrasing in all four languages'
Latin-script borrowings), defaulting to `ask` — the tutor is the safe
catch-all because it grounds and refuses.
"""

from __future__ import annotations

VALID_INTENTS = {"notes", "ask", "formula", "visual", "glossary", "concept"}

_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("notes", ("notes", "summary", "summarise", "summarize", "नोट्स", "সারাংশ", "ملاحظات")),
    ("formula", ("formula", "equation", "complexity", "फ़ॉर्मूला", "सूत्र", "সূত্র", "معادلة")),
    ("visual", ("diagram", "figure", "board", "picture", "चित्र", "आरेख", "চিত্র", "رسم")),
    ("glossary", ("meaning of", "glossary", "मतलब", "अर्थ", "মানে", "معنى")),
    ("concept", ("explain", "समझाओ", "समझाइए", "বুঝিয়ে", "اشرح")),
]


def resolve_intent(text: str | None, literal: str | None) -> str:
    if literal:
        lit = literal.strip().lower()
        if lit in VALID_INTENTS:
            return lit
    if not text:
        return "ask"
    low = text.lower()
    for intent, keys in _KEYWORDS:
        if any(k in low for k in keys):
            return intent
    return "ask"
