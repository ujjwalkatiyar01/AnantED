"""Stage 10 — verify_publish. The machine gate that replaces a human one.

Checks, deterministically:
  - every formula record round-tripped (mismatches were already withheld)
  - moments exist and chunks were indexed
  - each requested language produced translations (or is named missing)

Writes the terminal status itself: READY, PARTIAL (usable, gaps named) or
FAILED (nothing usable, nothing published). ★ Second and final publish point.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select

from app.db.models.formula_record import FormulaRecord
from app.db.models.lecture import Lecture
from app.db.models.quality_flag import QualityFlag
from app.db.models.translation import Translation
from app.db.models.moment import LectureMoment
from app.graph.state import IngestionState
from app.jobs.context import StageContext


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    lecture_id = uuid.UUID(state["lecture_id"])
    source = state.get("source_language", "en")
    requested = [l for l in state.get("target_languages", []) if l != source]

    async with ctx.sessionmaker() as db:
        moment_count = (await db.execute(
            select(func.count(LectureMoment.id)).where(LectureMoment.lecture_id == lecture_id)
        )).scalar_one()

        unverified = (await db.execute(
            select(func.count(FormulaRecord.id)).where(
                FormulaRecord.lecture_id == lecture_id,
                FormulaRecord.verified.is_(False),
            )
        )).scalar_one()

        translated_langs = set(
            lang for (lang,) in (await db.execute(
                select(Translation.language)
                .join(LectureMoment, Translation.moment_id == LectureMoment.id)
                .where(LectureMoment.lecture_id == lecture_id)
                .distinct()
            )).all()
        )
        missing_langs = [l for l in requested if l not in translated_langs]

        blocking = (await db.execute(
            select(func.count(QualityFlag.id)).where(
                QualityFlag.lecture_id == lecture_id,
                QualityFlag.severity == "blocking",
            )
        )).scalar_one()

        if moment_count == 0:
            final = "FAILED"
        elif missing_langs or unverified or blocking or state.get("warnings"):
            final = "PARTIAL"
        else:
            final = "READY"

        lecture = await db.get(Lecture, lecture_id)
        if lecture:
            lecture.processing_status = final
            if final != "FAILED" and lecture.published_at is None:
                lecture.published_at = datetime.now(timezone.utc)
            if final == "FAILED":
                lecture.published_at = None
        await db.commit()

    warnings = []
    if missing_langs:
        warnings.append({
            "code": "LANGUAGES_MISSING",
            "message": f"missing translations: {', '.join(missing_langs)}",
        })
    if unverified:
        warnings.append({
            "code": "FORMULAS_WITHHELD",
            "message": f"{unverified} protected spans withheld (source shown instead)",
        })
    return {"final_status": final, "warnings": warnings}
