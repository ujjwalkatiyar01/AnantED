"""Stage progress writer. Counts, never percentages."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.processing_run import ProcessingRun


async def mark_stage(
    db: AsyncSession,
    run: ProcessingRun,
    stage: str,
    state: str,
    *,
    elapsed_ms: int | None = None,
    done: int | None = None,
    total: int | None = None,
    error: str | None = None,
) -> None:
    states = dict(run.stage_states or {})
    entry: dict = {"state": state}
    if elapsed_ms is not None:
        entry["ms"] = elapsed_ms
    if done is not None:
        entry["done"] = done
    if total is not None:
        entry["total"] = total
    if error is not None:
        entry["error"] = error
    states[stage] = entry
    run.stage_states = states
    run.current_stage = stage if state == "running" else run.current_stage
    if state == "failed":
        run.error = {"stage": stage, "message": error or "unknown"}
        run.finished_at = datetime.now(timezone.utc)
    await db.flush()
