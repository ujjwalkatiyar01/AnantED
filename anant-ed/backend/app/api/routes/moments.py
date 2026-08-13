"""Moments: the timeline. Falls back to source text when a translation has
not landed; formulaVerified=false means the source is shown instead."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import CurrentUser, DbDep
from app.core.permissions import authorize_lecture_access
from app.db.models.formula_record import FormulaRecord
from app.db.repositories import lecture_repo, moment_repo

router = APIRouter(prefix="/lectures", tags=["moments"])


async def _unverified_moments(db, lecture_id, language: str) -> set[str]:
    q = select(FormulaRecord.moment_id).where(
        FormulaRecord.lecture_id == lecture_id,
        FormulaRecord.language == language,
        FormulaRecord.verified.is_(False),
    )
    return {str(m) for (m,) in (await db.execute(q)).all()}


@router.get("/{lecture_id}/moments")
async def list_moments(
    lecture_id: str, db: DbDep, user: CurrentUser, lang: str = "en", limit: int = 50,
) -> dict:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, user, lecture, "view")

    moments = await moment_repo.list_for_lecture(db, lecture.id)
    translations = await moment_repo.translations_for(db, [m.id for m in moments], lang)
    unverified = await _unverified_moments(db, lecture.id, lang)
    translation_available = bool(translations) or lang == lecture.source_language

    items = []
    for m in moments[:limit]:
        t = translations.get(str(m.id))
        items.append({
            "id": str(m.id),
            "sequenceNo": m.sequence_no,
            "startMs": m.start_ms,
            "endMs": m.end_ms,
            "topicLabel": m.topic_label,
            "keyTakeaway": m.key_takeaway,
            "originalTranscript": m.original_transcript,
            "translatedTranscript": t.text if t else None,
            "ocrText": m.ocr_text,
            "formulaLatex": m.formula_latex,
            "formulaVerified": str(m.id) not in unverified,
            "assetIds": m.asset_ids,
        })
    return {"language": lang, "translationAvailable": translation_available,
            "items": items, "nextCursor": None}


@router.get("/{lecture_id}/moments/{moment_id}")
async def get_moment(
    lecture_id: str, moment_id: str, db: DbDep, user: CurrentUser, lang: str = "en",
) -> dict:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, user, lecture, "view")
    m = await moment_repo.get_in_lecture_or_404(db, lecture.id, moment_id)
    t = (await moment_repo.translations_for(db, [m.id], lang)).get(str(m.id))
    unverified = await _unverified_moments(db, lecture.id, lang)
    return {
        "id": str(m.id),
        "sequenceNo": m.sequence_no,
        "startMs": m.start_ms,
        "endMs": m.end_ms,
        "topicLabel": m.topic_label,
        "keyTakeaway": m.key_takeaway,
        "originalTranscript": m.original_transcript,
        "translatedTranscript": t.text if t else None,
        "ocrText": m.ocr_text,
        "formulaLatex": m.formula_latex,
        "formulaVerified": str(m.id) not in unverified,
        "assetIds": m.asset_ids,
    }
