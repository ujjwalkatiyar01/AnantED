"""Stage 06b — Sense Resolver. The sharpest differentiator.

Hybrid, lexicon-first: a term in the curated lexicon resolves deterministically
from board evidence — no model call, no way to be wrong on stage (risk R18).
Unlisted ambiguous-looking terms go to the provider's LLM path. Confidence
below the floor leaves the term in the source language with resolved=false.
Whatever is decided is locked lecture-wide by the UNIQUE (lecture_id, term)
constraint.
"""

from __future__ import annotations

import re
import uuid

from app.db.models.quality_flag import QualityFlag
from app.db.models.sense_decision import SenseDecision
from app.graph.state import IngestionState
from app.jobs.context import StageContext
from app.lexicon.ambiguous_terms import (
    CONFIDENCE_FLOOR,
    LEXICON_CONFIDENCE,
    evidence_match,
    load_lexicon,
)
from app.providers.base import ProviderUnavailable


def _fmt_ms(ms: int) -> str:
    return f"{ms // 60000:02d}:{(ms % 60000) // 1000:02d}"


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    lexicon = load_lexicon()
    moments = state.get("moments", [])
    board_text_all = "\n".join(m.get("ocr_text") or "" for m in moments)
    transcript_all = " ".join(m["original_transcript"] for m in moments).lower()
    target_langs = [l for l in state.get("target_languages", []) if l != state.get("source_language")]

    decisions: list[dict] = []
    warnings: list[dict] = []
    seen: set[str] = set()

    for term_key, spec in lexicon.items():
        if term_key in seen or not re.search(rf"\b{re.escape(term_key)}\b", transcript_all):
            continue
        seen.add(term_key)

        # find the moment where the term first appears, for the evidence link
        evidence_moment = next(
            (m for m in moments if re.search(rf"\b{re.escape(term_key)}\b",
                                             m["original_transcript"], re.IGNORECASE)),
            None,
        )
        matched = evidence_match(spec, board_text_all)
        rejected = []
        for lang in target_langs:
            rejected.extend(spec.rejected.get(lang, []))

        if matched:
            board_moment = evidence_moment
            evidence_line = (
                f"board showed '{matched}' "
                f"at {_fmt_ms(board_moment['start_ms']) if board_moment else '00:00'}"
            )
            decisions.append({
                "term": term_key,
                "chosen_sense": spec.computing_sense,
                "keep_source_term": spec.keep_source_term,
                "rejected": rejected,
                "evidence": evidence_line,
                "evidence_moment_id": evidence_moment["id"] if evidence_moment else None,
                "evidence_asset_id": (evidence_moment["asset_ids"][0]
                                      if evidence_moment and evidence_moment["asset_ids"] else None),
                "confidence": LEXICON_CONFIDENCE,
                "resolved": True,
                "path": "lexicon",
            })
        else:
            # no board support: try the LLM path, else leave in source language
            try:
                choice = await ctx.provider.resolve_sense(
                    term=term_key,
                    candidates=rejected or [spec.computing_sense],
                    transcript_context=(evidence_moment or {}).get("original_transcript", "")[:600],
                    board_text=board_text_all[:400],
                    visual_type="unknown",
                    target_language=target_langs[0] if target_langs else "hi",
                )
                resolved = choice.confidence >= CONFIDENCE_FLOOR
                decisions.append({
                    "term": term_key,
                    "chosen_sense": choice.chosen_sense or spec.computing_sense,
                    "keep_source_term": True,
                    "rejected": choice.rejected,
                    "evidence": choice.evidence,
                    "evidence_moment_id": evidence_moment["id"] if evidence_moment else None,
                    "evidence_asset_id": None,
                    "confidence": choice.confidence,
                    "resolved": resolved,
                    "path": "llm",
                })
                if not resolved:
                    warnings.append({"code": "SENSE_UNRESOLVED", "message": f"'{term_key}' kept in source language"})
            except ProviderUnavailable:
                decisions.append({
                    "term": term_key,
                    "chosen_sense": spec.computing_sense,
                    "keep_source_term": True,
                    "rejected": rejected,
                    "evidence": "no provider available; term kept in source language",
                    "evidence_moment_id": None,
                    "evidence_asset_id": None,
                    "confidence": 0.0,
                    "resolved": False,
                    "path": "fallback",
                })

    async with ctx.sessionmaker() as db:
        for d in decisions:
            db.add(SenseDecision(
                lecture_id=uuid.UUID(state["lecture_id"]),
                term=d["term"],
                chosen_sense=d["chosen_sense"],
                keep_source_term=d["keep_source_term"],
                rejected=d["rejected"],
                evidence=d["evidence"],
                evidence_moment_id=uuid.UUID(d["evidence_moment_id"]) if d["evidence_moment_id"] else None,
                evidence_asset_id=uuid.UUID(d["evidence_asset_id"]) if d["evidence_asset_id"] else None,
                confidence=d["confidence"],
                resolved=d["resolved"],
            ))
            if not d["resolved"]:
                db.add(QualityFlag(
                    lecture_id=uuid.UUID(state["lecture_id"]),
                    stage="sense_resolve",
                    code="SENSE_UNRESOLVED",
                    severity="info",
                    message=f"'{d['term']}' left in source language (confidence {d['confidence']:.2f})",
                ))
        await db.commit()

    return {"sense_decisions": decisions, "warnings": warnings}
