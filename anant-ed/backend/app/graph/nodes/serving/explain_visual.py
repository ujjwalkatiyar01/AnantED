"""Serving — explain a board visual. Reads the stored analysis; a degraded
(OCR-derived) description says so via qualityStatus, never disguises it."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.asset import LectureAsset
from app.db.models.moment import LectureMoment
from app.graph.state import ServingState


async def run(state: ServingState, db: AsyncSession) -> ServingState:
    lecture_id = state["lecture_id"]
    asset_id = state.get("asset_id")

    q = select(LectureAsset).where(LectureAsset.lecture_id == lecture_id)
    if asset_id:
        q = q.where(LectureAsset.id == asset_id)
    else:
        q = q.where(LectureAsset.visual_type.in_(["diagram", "graph", "chart"]))
    asset = (await db.execute(q.limit(1))).scalar_one_or_none()

    if asset is None or not asset.visual_description:
        state["grounded"] = False
        state["answer"] = ""
        state["citations"] = []
        state["retrieved"] = []
        state["refusal_reason"] = "NO_VISUAL"
        return state

    # link the moments whose span contains the capture time
    linked = []
    if asset.captured_at_ms is not None:
        mq = select(LectureMoment).where(
            LectureMoment.lecture_id == lecture_id,
            LectureMoment.start_ms <= asset.captured_at_ms,
            LectureMoment.end_ms >= asset.captured_at_ms,
        )
        linked = list((await db.execute(mq)).scalars())

    degraded = "degraded" in (asset.visual_description or "").lower()
    state["grounded"] = True
    state["answer"] = asset.visual_description
    state["visual_type"] = asset.visual_type or "unknown"          # type: ignore[typeddict-unknown-key]
    state["quality_status"] = "degraded" if degraded else "ok"     # type: ignore[typeddict-unknown-key]
    state["citations"] = [
        {"momentId": str(m.id), "startMs": m.start_ms, "endMs": m.end_ms,
         "transcriptSnippet": m.original_transcript[:160], "assetId": str(asset.id)}
        for m in linked
    ]
    state["retrieved"] = [{"moment_id": str(m.id)} for m in linked]
    state["refusal_reason"] = None
    return state
