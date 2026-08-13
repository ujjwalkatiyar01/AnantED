"""Ask — the grounded, stateless Q&A. Refusal is a 200, not an error.

Server-side guarantees enforced regardless of model output: retrieval filters
on the authorised lectureId before similarity; every returned momentId is a
member of the retrieved set (citation validator); persona is resolved from the
authenticated user and its label never leaves the server.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbDep, TeacherUser
from app.core.config import get_settings
from app.core.permissions import authorize_lecture_access
from app.core.rate_limit import check_qa
from app.db.models.question import Question
from app.db.repositories import lecture_repo, question_repo
from app.graph.serving_graph import serve
from app.personas.directives import NEUTRAL
from app.providers.registry import get_provider
from app.schemas.qa import AskRequest

router = APIRouter(prefix="/lectures", tags=["qa"])


@router.post("/{lecture_id}/ask")
async def ask(lecture_id: str, body: AskRequest, db: DbDep, user: CurrentUser) -> dict:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, user, lecture, "ask")

    s = get_settings()
    check_qa(str(user.id), str(lecture.id), s.QA_PER_MINUTE, s.QA_PER_DAY)

    persona = (user.persona or NEUTRAL) if user.role == "student" else NEUTRAL
    state = await serve(
        db, get_provider(),
        lecture_id=lecture.id,
        user_id=str(user.id),
        language=body.language,
        question=body.question,
        intent_literal=body.intent,
        persona=persona,
        comm_band=user.comm_band,
    )

    question_id = uuid.uuid4()
    db.add(Question(
        id=question_id,
        lecture_id=lecture.id,
        user_id=user.id,
        language=body.language,
        intent=state["intent"],
        question_text=body.question,
        answer_text=state.get("answer", ""),
        grounded=bool(state.get("grounded")),
        refusal_reason=state.get("refusal_reason"),
        cited_moment_ids=[c["momentId"] for c in state.get("citations", [])],
        persona_applied=persona,
        provider=get_provider().name,
    ))
    await db.commit()

    response = {
        "questionId": str(question_id),
        "grounded": bool(state.get("grounded")),
        "intent": state["intent"],
        "answer": state.get("answer", ""),
        "citations": state.get("citations", []),
        "modelPath": get_provider().name,
    }
    if not state.get("grounded"):
        response["refusalReason"] = state.get("refusal_reason")
        response["lectureCovers"] = state.get("lecture_covers", [])
    return response


@router.get("/{lecture_id}/questions")
async def list_questions(lecture_id: str, db: DbDep, teacher: TeacherUser) -> dict:
    """Teacher only — and WITHOUT student identity. Anonymity is enforced
    here, not by the UI choosing what to render."""
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, teacher, lecture, "manage")
    questions = await question_repo.list_for_lecture(db, lecture.id)
    return {
        "items": [
            {
                "id": str(q.id),
                "language": q.language,
                "intent": q.intent,
                "questionText": q.question_text,
                "grounded": q.grounded,
                "refusalReason": q.refusal_reason,
                "createdAt": q.created_at.isoformat() if q.created_at else None,
                # no userId, no display name — ever
            }
            for q in questions
        ]
    }
