"""Glossary (locked senses with evidence) and visual explanation."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbDep
from app.core.permissions import authorize_lecture_access
from app.db.repositories import asset_repo, lecture_repo, sense_repo
from sqlalchemy import select

from app.db.models.moment import LectureMoment

router = APIRouter(prefix="/lectures", tags=["glossary"])


@router.get("/{lecture_id}/glossary")
async def get_glossary(lecture_id: str, db: DbDep, user: CurrentUser, lang: str = "hi") -> dict:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, user, lecture, "view")
    decisions = await sense_repo.list_for_lecture(db, lecture.id)
    return {
        "lectureId": str(lecture.id),
        "language": lang,
        "items": [
            {
                "term": d.term,
                "chosenSense": d.chosen_sense,
                "keptInEnglish": d.keep_source_term,
                "rejected": d.rejected,
                "evidence": d.evidence,
                "evidenceMomentId": str(d.evidence_moment_id) if d.evidence_moment_id else None,
                "evidenceAssetId": str(d.evidence_asset_id) if d.evidence_asset_id else None,
                "confidence": d.confidence,
                "resolved": d.resolved,
            }
            for d in decisions
        ],
    }


@router.get("/{lecture_id}/explain-visual/{asset_id}")
async def explain_visual(
    lecture_id: str, asset_id: str, db: DbDep, user: CurrentUser,
    lang: str = "en", detail: str = "simple",
) -> dict:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, user, lecture, "view")
    asset = await asset_repo.get_in_lecture_or_404(db, lecture.id, asset_id)

    linked = []
    if asset.captured_at_ms is not None:
        q = select(LectureMoment.id).where(
            LectureMoment.lecture_id == lecture.id,
            LectureMoment.start_ms <= asset.captured_at_ms,
            LectureMoment.end_ms >= asset.captured_at_ms,
        )
        linked = [str(m) for (m,) in (await db.execute(q)).all()]

    degraded = "degraded" in (asset.visual_description or "").lower()
    return {
        "assetId": str(asset.id),
        "visualType": asset.visual_type or "unknown",
        "description": asset.ocr_text or "",
        "explanation": asset.visual_description or "",
        "linkedMomentIds": linked,
        "qualityStatus": "degraded" if degraded else "ok",
    }
