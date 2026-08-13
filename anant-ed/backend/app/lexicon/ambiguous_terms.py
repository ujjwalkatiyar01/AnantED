"""Loader for the curated sense lexicon.

The deterministic path of the Sense Resolver: a term listed here resolves from
board evidence with no model call. Terms not listed fall through to the LLM
path (provider.resolve_sense). Confidence below 0.7 leaves the term in the
source language — stated, never guessed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

_LEXICON_DIR = Path(__file__).parent / "subjects"

CONFIDENCE_FLOOR = 0.7
LEXICON_CONFIDENCE = 0.95  # deterministic path: evidence keyword literally on the board


@dataclass(frozen=True)
class AmbiguousTerm:
    term: str
    computing_sense: str
    keep_source_term: bool
    board_evidence: tuple[str, ...]
    rejected: dict[str, list[str]] = field(default_factory=dict)


@lru_cache
def load_lexicon() -> dict[str, AmbiguousTerm]:
    terms: dict[str, AmbiguousTerm] = {}
    for path in sorted(_LEXICON_DIR.glob("*.yaml")):
        data = yaml.safe_load(path.read_text()) or {}
        for name, spec in (data.get("terms") or {}).items():
            terms[name.lower()] = AmbiguousTerm(
                term=name.lower(),
                computing_sense=spec["computing_sense"],
                keep_source_term=bool(spec.get("keep_source_term", True)),
                board_evidence=tuple(x.lower() for x in spec.get("board_evidence", [])),
                rejected={k: list(v) for k, v in (spec.get("rejected") or {}).items()},
            )
    return terms


def evidence_match(term: AmbiguousTerm, board_text: str) -> str | None:
    """Return the matched keyword when the board supports the computing sense."""
    low = board_text.lower()
    for keyword in term.board_evidence:
        if keyword in low:
            return keyword
    return None
