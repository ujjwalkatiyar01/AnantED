"""Serving — glossary intent. Deterministic: the locked sense decisions with
their evidence. This IS the audit trail for the sharpest claim."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories import sense_repo
from app.graph.state import ServingState


async def run(state: ServingState, db: AsyncSession) -> ServingState:
    decisions = await sense_repo.list_for_lecture(db, state["lecture_id"])
    question = (state.get("question") or "").lower()

    matched = [d for d in decisions if d.term in question] or decisions
    if not matched:
        state["grounded"] = False
        state["answer"] = ""
        state["citations"] = []
        state["retrieved"] = []
        state["refusal_reason"] = "NO_GLOSSARY"
        return state

    lines = [
        f"{d.term}: {d.chosen_sense}"
        + (f" — kept in English ({d.evidence})" if d.keep_source_term else "")
        for d in matched
    ]
    state["grounded"] = True
    state["answer"] = "\n".join(lines)
    state["citations"] = [
        {"momentId": str(d.evidence_moment_id), "transcriptSnippet": d.evidence}
        for d in matched if d.evidence_moment_id
    ]
    state["retrieved"] = [{"moment_id": c["momentId"]} for c in state["citations"]]
    state["refusal_reason"] = None
    return state
