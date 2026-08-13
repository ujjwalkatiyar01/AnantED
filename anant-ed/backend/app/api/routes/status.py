"""Processing status. Stage names come from stages.py — the server drives the
list; the client renders whatever arrives. Counts, never percentages."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentUser, DbDep, TeacherUser
from app.core.errors import InvalidTransitionError
from app.core.permissions import authorize_lecture_access
from app.db.repositories import lecture_repo, run_repo
from app.jobs.runner import is_running, load_checkpoint, start_pipeline_task
from app.jobs.stages import PARALLEL_AFTER_PREPARE, STAGE_LABELS, STAGES_BY_DOOR, InputDoor
from sqlalchemy import select

from app.db.models.quality_flag import QualityFlag

router = APIRouter(prefix="/lectures", tags=["status"])


@router.get("/{lecture_id}/status")
async def get_status(lecture_id: str, db: DbDep, user: CurrentUser) -> dict:
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, user, lecture, "view")

    run = await run_repo.latest_for_lecture(db, lecture.id)
    door = InputDoor(lecture.input_door)
    stage_states = (run.stage_states if run else {}) or {}

    stages = []
    elapsed_total = 0
    for stage in STAGES_BY_DOOR[door]:
        entry = stage_states.get(stage.value, {})
        state = entry.get("state", "waiting")
        item = {"key": stage.value, "label": STAGE_LABELS[stage], "state": state}
        if "ms" in entry:
            item["elapsedMs"] = entry["ms"]
            elapsed_total += entry["ms"]
        if "done" in entry:
            item["done"], item["total"] = entry["done"], entry.get("total")
        if "error" in entry:
            item["error"] = entry["error"]
        stages.append(item)

    warnings = [
        {"code": f.code, "message": f.message}
        for f in (await db.execute(
            select(QualityFlag).where(QualityFlag.lecture_id == lecture.id)
        )).scalars()
    ]

    return {
        "lectureId": str(lecture.id),
        "processingStatus": lecture.processing_status,
        "currentStage": run.current_stage if run else None,
        "elapsedMs": elapsed_total,
        "publishedAt": lecture.published_at.isoformat() if lecture.published_at else None,
        "stages": stages,
        "parallelGroup": [s.value for s in PARALLEL_AFTER_PREPARE
                          if s in STAGES_BY_DOOR[door]],
        "warnings": warnings,
        "retryable": lecture.processing_status in ("FAILED", "PARTIAL")
                     and not is_running(str(lecture.id)),
    }


@router.post("/{lecture_id}/retry")
async def retry(lecture_id: str, db: DbDep, teacher: TeacherUser) -> dict:
    """Recovery, not approval: it re-attempts what failed, resuming from the
    checkpoint. It cannot alter what publishes."""
    lecture = await lecture_repo.get_or_404(db, lecture_id)
    await authorize_lecture_access(db, teacher, lecture, "manage")
    if is_running(str(lecture.id)):
        raise InvalidTransitionError("A run is already active for this lecture.")
    resume = load_checkpoint(str(lecture.id)) is not None
    start_pipeline_task(str(lecture.id), resume=resume)
    return {"lectureId": str(lecture.id), "resumed": resume}
