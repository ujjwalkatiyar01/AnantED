"""Notes. Persona is resolved server-side from the authenticated user — never
a query parameter, never in the response. First request per (lecture, language,
persona) generates and caches; later requests are served from cache."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbDep
from app.core.errors import NotReadyError
from app.core.permissions import authorize_lecture_access
from app.db.repositories import lecture_repo
from app.graph.nodes.serving.persona_adapter import notes_for_persona
from app.personas.directives import NEUTRAL
from app.providers.registry import get_provider

router = APIRouter(prefix="/lectures", tags=["notes"])


@router.get("/{lecture_id}/notes")
async def get_notes(
    lecture_id: str, db: DbDep, user: CurrentUser,
    lang: str = "en", detail: str = "simple",
) -> dict:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, user, lecture, "view")

    persona = (user.persona or NEUTRAL) if user.role == "student" else NEUTRAL
    note = await notes_for_persona(
        db, get_provider(), lecture.id, lang, persona, user.comm_band
    )
    if note is None:
        raise NotReadyError("Notes have not been written yet for this language.")
    await db.commit()  # persist a freshly adapted persona set

    points = note.topic_wise_key_points
    if detail == "simple":
        points = [
            {**topic, "points": topic.get("points", [])[:2]} for topic in points
        ]

    # persona label deliberately absent from the payload
    return {
        "lectureId": str(lecture.id),
        "language": lang,
        "detail": detail,
        "sections": {
            "overview": note.overview,
            "topicWiseKeyPoints": points,
            "glossary": note.glossary,
            "recap": note.recap,
        },
        "updatedAt": note.created_at.isoformat() if note.created_at else None,
    }
