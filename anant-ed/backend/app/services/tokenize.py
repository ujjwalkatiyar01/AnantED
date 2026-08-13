"""Script-aware tokenisation, shared by embeddings and retrieval.

Both need to split text into comparable units, and both must agree — a chunk
tokenised one way and a question tokenised another would never overlap.

The hard case is CJK. Chinese and Japanese are written without spaces, so a
plain `\\w+` split returns one token per sentence: the embedding degenerates to
a single hashed value, and the retrieval lexical anchor can never match. Both
would fail closed, meaning every Chinese question gets refused.

So CJK runs are emitted as characters *and* adjacent bigrams. Bigrams carry
most of the word-level meaning in Chinese without needing a segmenter
dictionary, and characters keep single-character words reachable.
"""

from __future__ import annotations

import re

# Unicode blocks written without spaces: CJK ideographs, kana, hangul syllables.
_CJK_RANGES = (
    "぀-ヿ"  # hiragana + katakana
    "㐀-䶿"  # CJK extension A
    "一-鿿"  # CJK unified ideographs
    "豈-﫿"  # CJK compatibility ideographs
    "가-힯"  # hangul syllables
)

_CJK_RE = re.compile(f"[{_CJK_RANGES}]+")

# Python's \w is Unicode-aware but only matches *alphanumerics*, which excludes
# combining marks (category Mn/Mc). Indic vowel signs are combining marks, so
# \w alone splits "బైనరీ" and "தமிழ்" at every matra and the fragments are then
# discarded as too short. Each script's full block is listed so its marks stay
# attached to the letter they modify.
_SCRIPT_RANGES = (
    "̀-ͯ"  # combining diacriticals (decomposed Latin)
    "ऀ-ॿ"  # Devanagari — Hindi, Marathi
    "ঀ-৿"  # Bengali
    "஀-௿"  # Tamil
    "ఀ-౿"  # Telugu
    "؀-ۿ"  # Arabic
    "ݐ-ݿ"  # Arabic supplement
)
_WORD_RE = re.compile(f"[\\w{_SCRIPT_RANGES}]+", re.UNICODE)


def tokens(text: str) -> list[str]:
    """Lowercased comparable units. Order is not meaningful to callers."""
    out: list[str] = []
    lowered = text.lower()

    for run in _CJK_RE.findall(lowered):
        out.extend(run)  # single characters
        out.extend(run[i : i + 2] for i in range(len(run) - 1))  # bigrams

    # strip CJK before word-splitting so a mixed sentence is not double-counted
    remainder = _CJK_RE.sub(" ", lowered)
    out.extend(_WORD_RE.findall(remainder))
    return out


def has_cjk(text: str) -> bool:
    return _CJK_RE.search(text) is not None
