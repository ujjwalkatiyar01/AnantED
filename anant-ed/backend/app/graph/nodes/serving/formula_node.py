"""Serving — formula intent. Deterministic: reads stored moments and formula
records; no model call. A withheld (unverified) formula shows the source form
and says so."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.formula_record import FormulaRecord
from app.db.models.moment import LectureMoment
from app.graph.state import ServingState


async def run(state: ServingState, db: AsyncSession) -> ServingState:
    lecture_id = state["lecture_id"]
    q = (
        select(LectureMoment)
        .where(LectureMoment.lecture_id == lecture_id,
               LectureMoment.formula_latex.is_not(None))
        .order_by(LectureMoment.start_ms)
    )
    moments = list((await db.execute(q)).scalars())
    if not moments:
        state["grounded"] = False
        state["answer"] = ""
        state["citations"] = []
        state["refusal_reason"] = "NO_FORMULA_IN_LECTURE"
        state["retrieved"] = []
        return state

    unverified = {
        str(r.moment_id)
        for r in (await db.execute(
            select(FormulaRecord).where(
                FormulaRecord.lecture_id == lecture_id,
                FormulaRecord.verified.is_(False),
            )
        )).scalars()
    }

    lines = []
    citations = []
    for m in moments:
        status = "needs review — source shown" if str(m.id) in unverified else "verified"
        lines.append(f"{m.formula_latex}  ({status})")
        citations.append({
            "momentId": str(m.id), "startMs": m.start_ms, "endMs": m.end_ms,
            "transcriptSnippet": (m.original_transcript or "")[:160],
            "formulaLatex": m.formula_latex,
            "formulaVerified": str(m.id) not in unverified,
        })

    state["grounded"] = True
    state["answer"] = "\n".join(lines)
    state["citations"] = citations
    state["retrieved"] = [{"moment_id": c["momentId"]} for c in citations]
    state["refusal_reason"] = None
    return state
