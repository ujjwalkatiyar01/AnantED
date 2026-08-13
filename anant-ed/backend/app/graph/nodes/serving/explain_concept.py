"""Serving — explain-a-concept. Same grounding machinery as the tutor with a
reframed prompt: the concept name becomes the retrieval query."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.graph.nodes.serving import tutor_node
from app.graph.state import ServingState
from app.providers.base import Provider


async def run(state: ServingState, db: AsyncSession, provider: Provider) -> ServingState:
    concept = state.get("question") or ""
    state["question"] = f"Explain this concept from the lecture: {concept}"
    result = await tutor_node.run(state, db, provider)
    result["question"] = concept
    return result
