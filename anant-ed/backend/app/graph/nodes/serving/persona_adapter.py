"""Serving — persona adapter.

Persona conditioning is notes-only by decision (CLAUDE.md): for notes it
rewrites the neutral cached set under the student's directive and caches the
result per (lecture, language, persona). For every other intent it only sets
the directive that generation already used — it never rewrites answers, so
facts cannot drift after the citation check that follows.
"""

from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.note import Note
from app.db.repositories import note_repo
from app.personas.directives import NEUTRAL, directive_for
from app.providers.base import Provider, ProviderUnavailable


async def notes_for_persona(
    db: AsyncSession,
    provider: Provider,
    lecture_id,
    language: str,
    persona: str,
    comm_band: str | None,
) -> Note | None:
    """Serve cached persona notes, generating them from the neutral set on
    first request. Falls back to neutral when the provider is down — degraded
    delivery, identical facts."""
    if persona != NEUTRAL:
        cached = await note_repo.get(db, lecture_id, language, persona)
        if cached:
            return cached

    neutral = await note_repo.get(db, lecture_id, language, NEUTRAL)
    if neutral is None or persona == NEUTRAL:
        return neutral

    directive = directive_for(persona, comm_band)
    moments_view = [
        {"id": mid, "original_transcript": "", "topic_label": t.get("topic"),
         "key_takeaway": "; ".join(t.get("points", []))}
        for t in neutral.topic_wise_key_points
        for mid in (t.get("sourceMomentIds") or [""])[:1]
    ]
    try:
        data = await provider.write_notes(moments_view, language, directive)
    except ProviderUnavailable:
        return neutral

    adapted = Note(
        id=uuid.uuid4(),
        lecture_id=neutral.lecture_id,
        language=language,
        persona=persona,
        overview=data.get("overview", neutral.overview),
        topic_wise_key_points=data.get("topic_wise_key_points", neutral.topic_wise_key_points),
        glossary=neutral.glossary,          # sense decisions never restyled
        recap=data.get("recap", neutral.recap),
        source_moment_ids=neutral.source_moment_ids,  # attribution is inherited, not invented
    )
    db.add(adapted)
    await db.flush()
    return adapted
