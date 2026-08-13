"""Serving — notes intent inside the chat surface. Chat answers with the
overview and points the client at the full notes endpoint; the notes endpoint
itself is api/routes/notes.py, which shares persona_adapter."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories import note_repo
from app.graph.state import ServingState
from app.personas.directives import NEUTRAL


async def run(state: ServingState, db: AsyncSession) -> ServingState:
    note = await note_repo.get(
        db, state["lecture_id"], state.get("language", "en"),
        state.get("persona") or NEUTRAL,
    ) or await note_repo.get(db, state["lecture_id"], state.get("language", "en"), NEUTRAL)

    if note is None:
        state["grounded"] = False
        state["answer"] = ""
        state["citations"] = []
        state["retrieved"] = []
        state["refusal_reason"] = "NOTES_NOT_READY"
        return state

    state["grounded"] = True
    state["answer"] = note.overview
    state["citations"] = [
        {"momentId": mid} for mid in (note.source_moment_ids or [])[:3]
    ]
    state["retrieved"] = [{"moment_id": mid} for mid in note.source_moment_ids or []]
    state["refusal_reason"] = None
    return state
