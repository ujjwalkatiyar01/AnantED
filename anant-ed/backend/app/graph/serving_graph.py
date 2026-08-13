"""Graph B — serving. One request wakes one node.

request → intent router → one node → (persona directive already applied at
generation) → citation validator, always, unconditionally, last.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.graph.nodes.serving import (
    citation_validator,
    explain_concept,
    explain_visual,
    formula_node,
    glossary_node,
    notes_node,
    tutor_node,
)
from app.graph.routers import resolve_intent
from app.graph.state import ServingState
from app.personas.directives import directive_for
from app.providers.base import Provider


async def serve(
    db: AsyncSession,
    provider: Provider,
    *,
    lecture_id,
    user_id: str,
    language: str,
    question: str | None,
    intent_literal: str | None,
    persona: str | None,
    comm_band: str | None,
    asset_id: str | None = None,
) -> ServingState:
    intent = resolve_intent(question, intent_literal)
    state: ServingState = {
        "lecture_id": lecture_id,
        "user_id": user_id,
        "language": language,
        "intent": intent,
        "question": question,
        "asset_id": asset_id,
        "persona": persona or "",
        "directive": directive_for(persona, comm_band),
        "warnings": [],
    }

    if intent == "notes":
        state = await notes_node.run(state, db)
    elif intent == "formula":
        state = await formula_node.run(state, db)
    elif intent == "glossary":
        state = await glossary_node.run(state, db)
    elif intent == "visual":
        state = await explain_visual.run(state, db)
    elif intent == "concept":
        state = await explain_concept.run(state, db, provider)
    else:
        state = await tutor_node.run(state, db, provider)

    # last, always — after any conditioning, before anything leaves the server
    state = citation_validator.run(state)
    return state
