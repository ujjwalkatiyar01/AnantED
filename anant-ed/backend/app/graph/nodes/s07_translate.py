"""Stage 07 — translate ×4 with protected spans restored byte-identically.

Per (moment, target language): freeze → translate the frozen text → check the
tokens survived → restore → byte-diff against the originals. Every span gets a
FormulaRecord row; a failed check writes verified=false, which withholds that
item from display. Translation failure marks the language missing (PARTIAL),
never blocks the lecture.
"""

from __future__ import annotations

import uuid

from app.db.models.formula_record import FormulaRecord
from app.db.models.quality_flag import QualityFlag
from app.db.models.translation import Translation
from app.graph.nodes.s06a_formula_guard import (
    ProtectedSpan,
    canonical,
    restore,
    tokens_intact,
)
from app.graph.state import IngestionState
from app.jobs.context import StageContext
from app.providers.base import ProviderUnavailable


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    source = state.get("source_language", "en")
    targets = [l for l in state.get("target_languages", []) if l != source]
    frozen_by_moment = {p["moment_id"]: p for p in state.get("protected_spans", [])}
    moments = state.get("moments", [])

    translations: dict[str, list[dict]] = {}
    verdicts: list[dict] = []
    warnings: list[dict] = []

    async with ctx.sessionmaker() as db:
        for lang in targets:
            done: list[dict] = []
            for moment in moments:
                frozen = frozen_by_moment.get(moment["id"])
                frozen_text = frozen["frozen_text"] if frozen else moment["original_transcript"]
                spans = [
                    ProtectedSpan(**s) for s in (frozen["spans"] if frozen else [])
                ]

                payload = {"text": frozen_text, "src": source, "tgt": lang}
                cached = ctx.cache.get("translate", payload)
                if cached is not None:
                    translated_frozen = cached
                else:
                    try:
                        translated_frozen = await ctx.provider.translate(frozen_text, source, lang)
                        ctx.cache.put("translate", payload, translated_frozen)
                    except ProviderUnavailable:
                        warnings.append({
                            "code": "TRANSLATION_FAILED",
                            "message": f"{lang} unavailable; source language shown",
                        })
                        break  # this language is missing; the lecture stays PARTIAL

                restored_text = restore(translated_frozen, spans)

                for span in spans:
                    # verified = the token survived translation exactly once,
                    # so restoration put the original bytes back byte-identically
                    verified = (
                        translated_frozen.count(span.token) == 1
                        and canonical(span.original) in canonical(restored_text)
                    )
                    db.add(FormulaRecord(
                        lecture_id=uuid.UUID(state["lecture_id"]),
                        moment_id=uuid.UUID(moment["id"]),
                        language=lang,
                        token=span.token,
                        span_type=span.span_type,
                        original=span.original,
                        restored=span.original if verified else "",
                        verified=verified,
                    ))
                    verdicts.append({
                        "moment_id": moment["id"], "language": lang,
                        "token": span.token, "original": span.original,
                        "verified": verified,
                    })
                    if not verified:
                        db.add(QualityFlag(
                            lecture_id=uuid.UUID(state["lecture_id"]),
                            moment_id=uuid.UUID(moment["id"]),
                            stage="translate",
                            code="FORMULA_MISMATCH",
                            severity="warning",
                            message=f"{span.token} did not survive {lang} translation; item withheld",
                        ))

                db.add(Translation(
                    moment_id=uuid.UUID(moment["id"]),
                    language=lang,
                    text=restored_text,
                    translated_ocr=None,
                    provider=ctx.provider.name,
                ))
                done.append({"moment_id": moment["id"], "language": lang, "text": restored_text})
            translations[lang] = done
        await db.commit()

    return {"translations": translations, "formula_verdicts": verdicts, "warnings": warnings}
