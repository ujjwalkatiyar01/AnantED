"""Stage 06a — Formula & Technical-Term Guard.

Freeze anything maths-shaped or lexicon-protected into <FORMULA_NN>/<TERM_NN>
tokens BEFORE translation; restore after; compare byte-for-byte (after
whitespace canonicalisation). The freeze/restore pair is pure and unit-tested;
a mismatch downstream withholds the item rather than publishing a corrupted
formula.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from app.graph.state import IngestionState
from app.jobs.context import StageContext
from app.lexicon.protected_terms import FORMULA_PATTERNS, PROTECTED_TERMS


@dataclass(frozen=True)
class ProtectedSpan:
    token: str          # <FORMULA_01>
    span_type: str      # formula | term
    original: str


def canonical(text: str) -> str:
    """Whitespace + unicode canonicalisation applied before the byte diff.
    Documented normalisation, not silent forgiveness (risk R17)."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


def freeze(text: str) -> tuple[str, list[ProtectedSpan]]:
    spans: list[ProtectedSpan] = []
    counters = {"formula": 0, "term": 0}

    def _replace(match: re.Match, span_type: str) -> str:
        counters[span_type] += 1
        token = f"<{span_type.upper()}_{counters[span_type]:02d}>"
        spans.append(ProtectedSpan(token=token, span_type=span_type, original=match.group(0)))
        return token

    frozen = text
    for pattern in FORMULA_PATTERNS:
        frozen = pattern.sub(lambda m: _replace(m, "formula"), frozen)

    if PROTECTED_TERMS:
        term_pattern = re.compile(
            r"\b(" + "|".join(
                re.escape(t) for t in sorted(PROTECTED_TERMS, key=len, reverse=True)
            ) + r")\b",
            re.IGNORECASE,
        )
        frozen = term_pattern.sub(lambda m: _replace(m, "term"), frozen)
    return frozen, spans


def restore(frozen_text: str, spans: list[ProtectedSpan]) -> str:
    restored = frozen_text
    for span in spans:
        restored = restored.replace(span.token, span.original, 1)
    return restored


def verify_roundtrip(original: str, restored: str) -> bool:
    return canonical(original) == canonical(restored)


def tokens_intact(translated: str, spans: list[ProtectedSpan]) -> bool:
    """Every frozen token must appear exactly once in the translated text."""
    return all(translated.count(s.token) == 1 for s in spans)


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    protected: list[dict] = []
    for moment in state.get("moments", []):
        frozen, spans = freeze(moment["original_transcript"])
        protected.append({
            "moment_id": moment["id"],
            "frozen_text": frozen,
            "spans": [
                {"token": s.token, "span_type": s.span_type, "original": s.original}
                for s in spans
            ],
        })
    return {"protected_spans": protected}
