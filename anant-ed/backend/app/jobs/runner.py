"""The ingestion runner.

Executes the door's stage list from app/jobs/stages.py in order, checkpointing
the full state to disk and the per-stage progress to processing_runs after
every stage. Re-invoking a failed run resumes at the failed stage with all
earlier work intact — transcription is never repeated because translation
failed (02-TRD §2.3).

This runner is the deterministic core; app/graph/ingestion_graph.py wires the
same node functions into LangGraph. The stage functions do not know which one
is driving them, which is exactly the removability promised in the TRD.
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.models.lecture import Lecture
from app.db.models.processing_run import ProcessingRun
from app.db.session import get_sessionmaker
from app.graph.nodes import (
    s01_prepare, s02_transcribe, s03_read_board, s04_analyze_visual,
    s05_reconcile, s06a_formula_guard, s06b_sense_resolver, s07_translate,
    s08_write_notes, s09_index_chunks, s10_verify_publish,
)
from app.graph.state import IngestionState, new_ingestion_state
from app.jobs.context import StageContext
from app.jobs.progress import mark_stage
from app.jobs.stages import STAGES_BY_DOOR, InputDoor, Stage
from app.providers.cache import ResponseCache
from app.providers.registry import get_provider
from app.services.storage import get_storage

log = get_logger(__name__)

NODE_BY_STAGE = {
    Stage.PREPARE: s01_prepare.run,
    Stage.TRANSCRIBE: s02_transcribe.run,
    Stage.READ_BOARD: s03_read_board.run,
    Stage.ANALYZE_VISUAL: s04_analyze_visual.run,
    Stage.RECONCILE: s05_reconcile.run,
    Stage.FORMULA_GUARD: s06a_formula_guard.run,
    Stage.SENSE_RESOLVE: s06b_sense_resolver.run,
    Stage.TRANSLATE: s07_translate.run,
    Stage.WRITE_NOTES: s08_write_notes.run,
    Stage.INDEX_CHUNKS: s09_index_chunks.run,
    Stage.VERIFY_PUBLISH: s10_verify_publish.run,
}

_active_runs: set[str] = set()


def lecture_dir(lecture_id: str) -> Path:
    d = get_settings().data_dir / "lectures" / lecture_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def _checkpoint_path(lecture_id: str) -> Path:
    return lecture_dir(lecture_id) / "checkpoint.json"


def save_checkpoint(state: IngestionState) -> None:
    _checkpoint_path(state["lecture_id"]).write_text(
        json.dumps(state, ensure_ascii=False, default=str)
    )


def load_checkpoint(lecture_id: str) -> IngestionState | None:
    path = _checkpoint_path(lecture_id)
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    data["door"] = InputDoor(data["door"])
    data["completed_stages"] = [Stage(s) for s in data.get("completed_stages", [])]
    return data  # type: ignore[return-value]


def is_running(lecture_id: str) -> bool:
    return lecture_id in _active_runs


async def run_pipeline(lecture_id: str, *, resume: bool = False) -> str:
    """Run (or resume) ingestion for one lecture. Returns the final status."""
    if lecture_id in _active_runs:
        return "ALREADY_RUNNING"
    _active_runs.add(lecture_id)
    try:
        return await _run(lecture_id, resume=resume)
    finally:
        _active_runs.discard(lecture_id)


async def _run(lecture_id: str, *, resume: bool) -> str:
    sessionmaker = get_sessionmaker()
    settings = get_settings()
    ldir = lecture_dir(lecture_id)

    state: IngestionState | None = load_checkpoint(lecture_id) if resume else None
    async with sessionmaker() as db:
        lecture = await db.get(Lecture, uuid.UUID(lecture_id))
        if lecture is None:
            return "FAILED"
        door = InputDoor(lecture.input_door)
        if state is None:
            meta_path = ldir / "input.json"
            meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
            state = new_ingestion_state(
                lecture_id=lecture_id,
                door=door,
                source_language=lecture.source_language,
                target_languages=list(lecture.target_languages or []),
                source_path=meta.get("source_path", ""),
                transcript_path=meta.get("transcript_path"),
                board_image_paths=meta.get("board_image_paths", []),
            )
            # doors without video get pre-seeded state instead of stages 1-4
            _seed_door_state(state, meta, door)
        run = ProcessingRun(
            lecture_id=uuid.UUID(lecture_id),
            door=door.value,
            provider=settings.MODEL_PROVIDER,
            resumed_count=1 if resume else 0,
        )
        db.add(run)
        lecture.processing_status = (
            lecture.processing_status if lecture.published_at else "PROCESSING"
        )
        if lecture.processing_status == "UPLOADED":
            lecture.processing_status = "PROCESSING"
        await db.commit()
        run_id = run.id
    state["run_id"] = str(run_id)

    ctx = StageContext(
        sessionmaker=sessionmaker,
        provider=get_provider(),
        storage=get_storage(),
        settings=settings,
        cache=ResponseCache(ldir),
        lecture_dir=ldir,
    )

    completed = set(state.get("completed_stages", []))
    for stage in STAGES_BY_DOOR[door]:
        if stage in completed:
            continue
        started = time.monotonic()
        async with sessionmaker() as db:
            run = await db.get(ProcessingRun, run_id)
            await mark_stage(db, run, stage.value, "running")
            await db.commit()
        try:
            updates = await NODE_BY_STAGE[stage](state, ctx)
            # merge: list-reducer fields append, everything else replaces
            for key, value in updates.items():
                if key == "warnings":
                    state["warnings"] = [*state.get("warnings", []), *value]
                else:
                    state[key] = value  # type: ignore[literal-required]
            state["completed_stages"] = [*state.get("completed_stages", []), stage]
            save_checkpoint(state)
            elapsed = int((time.monotonic() - started) * 1000)
            async with sessionmaker() as db:
                run = await db.get(ProcessingRun, run_id)
                await mark_stage(db, run, stage.value, "done", elapsed_ms=elapsed)
                await db.commit()
            log.info("stage done", extra={
                "lecture_id": lecture_id, "stage": stage.value,
                "elapsed_ms": elapsed, "provider": ctx.provider.name,
            })
        except Exception as exc:
            log.error("stage failed", extra={
                "lecture_id": lecture_id, "stage": stage.value,
                "err": type(exc).__name__,
            }, exc_info=True)
            save_checkpoint(state)
            async with sessionmaker() as db:
                run = await db.get(ProcessingRun, run_id)
                await mark_stage(db, run, stage.value, "failed", error=type(exc).__name__)
                lecture = await db.get(Lecture, uuid.UUID(lecture_id))
                # a failure before first publish fails the lecture; after
                # first publish it stays PARTIAL — students keep what exists
                if lecture and lecture.published_at is None:
                    lecture.processing_status = "FAILED"
                elif lecture:
                    lecture.processing_status = "PARTIAL"
                await db.commit()
            return "FAILED" if stage.value in ("prepare", "transcribe", "reconcile") else "PARTIAL"

    async with sessionmaker() as db:
        run = await db.get(ProcessingRun, run_id)
        if run:
            run.finished_at = datetime.now(timezone.utc)
            run.current_stage = None
            await db.commit()
    return state.get("final_status", "PARTIAL")


def _seed_door_state(state: IngestionState, meta: dict, door: InputDoor) -> None:
    """Doors B and C skip the video stages; their inputs become state directly."""
    if door == InputDoor.VIDEO:
        state.setdefault("capabilities", {})["has_timestamps"] = True
        return
    from app.services.transcript_parser import parse_transcript

    raw = Path(meta["transcript_path"]).read_text() if meta.get("transcript_path") else ""
    segments, has_ts = parse_transcript(raw, meta.get("transcript_filename", ""))
    state["segments"] = [
        {"start_ms": s.start_ms, "end_ms": s.end_ms, "text": s.text, "confidence": 1.0}
        for s in segments
    ]
    state.setdefault("capabilities", {})["has_timestamps"] = has_ts
    if door == InputDoor.TRANSCRIPT_WITH_BOARDS:
        state["frames"] = meta.get("frames", [])  # [{asset_id, path, captured_at_ms}]
    else:
        state["frames"] = []


def start_pipeline_task(lecture_id: str, *, resume: bool = False) -> asyncio.Task:
    """Fire-and-forget from the upload route; the route returns in
    milliseconds while this runs in the event loop."""
    return asyncio.create_task(run_pipeline(lecture_id, resume=resume))
