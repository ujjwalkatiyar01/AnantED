"""The supported languages. One list, derived everywhere.

Adding a language means editing this file and the frontend's mirror in
`frontend/src/lib/rtl.ts` — nothing else in the backend hardcodes a language
code. The database CHECK constraints in migration 001 are generated from
`CODES` and must be regenerated if this list changes.

`nllb` is the FLORES-200 code used by the local translation model. A wrong
code there silently produces the wrong language, so these are pinned per
language rather than guessed from the ISO code.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LanguageSpec:
    code: str
    english_name: str
    native_name: str
    script: str
    rtl: bool
    nllb: str


#: Ordered for display: English, Indian languages, Arabic, East Asian, European.
#: The first four are the ones PS-1 mandates; the rest extend the same engine.
LANGUAGES: tuple[LanguageSpec, ...] = (
    LanguageSpec("en", "English", "English", "Latn", False, "eng_Latn"),
    LanguageSpec("hi", "Hindi", "हिन्दी", "Deva", False, "hin_Deva"),
    LanguageSpec("bn", "Bangla", "বাংলা", "Beng", False, "ben_Beng"),
    LanguageSpec("mr", "Marathi", "मराठी", "Deva", False, "mar_Deva"),
    LanguageSpec("gu", "Gujarati", "ગુજરાતી", "Gujr", False, "guj_Gujr"),
    LanguageSpec("te", "Telugu", "తెలుగు", "Telu", False, "tel_Telu"),
    LanguageSpec("ta", "Tamil", "தமிழ்", "Taml", False, "tam_Taml"),
    LanguageSpec("pa", "Punjabi", "ਪੰਜਾਬੀ", "Guru", False, "pan_Guru"),
    LanguageSpec("ar", "Arabic", "العربية", "Arab", True, "arb_Arab"),
    LanguageSpec("zh", "Chinese", "中文", "Hans", False, "zho_Hans"),
    LanguageSpec("ja", "Japanese", "日本語", "Jpan", False, "jpn_Jpan"),
    LanguageSpec("ko", "Korean", "한국어", "Hang", False, "kor_Hang"),
    LanguageSpec("es", "Spanish", "Español", "Latn", False, "spa_Latn"),
    LanguageSpec("fr", "French", "Français", "Latn", False, "fra_Latn"),
)

BY_CODE: dict[str, LanguageSpec] = {spec.code: spec for spec in LANGUAGES}
CODES: tuple[str, ...] = tuple(spec.code for spec in LANGUAGES)
NLLB_CODES: dict[str, str] = {spec.code: spec.nllb for spec in LANGUAGES}
RTL_CODES: frozenset[str] = frozenset(spec.code for spec in LANGUAGES if spec.rtl)

DEFAULT_LANGUAGE = "en"


def is_supported(code: str) -> bool:
    return code in BY_CODE


def sql_check_list() -> str:
    """The CHECK-constraint literal, so the DDL cannot drift from this list."""
    return ",".join(f"'{code}'" for code in CODES)
