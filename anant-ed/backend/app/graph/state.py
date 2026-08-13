"""The clipboard.

One object travels the whole pipeline. Every node reads what it needs off it and
returns only the fields it changed. Nodes never call each other and never take
arguments beyond this state, which is what makes them testable in isolation and
lets LangGraph be removed without touching them.
"""

from __future__ import annotations

from typing import Annotated, Any, TypedDict

from app.jobs.stages import InputDoor, Stage


def merge_lists(left: list, right: list) -> list:
    """Reducer for fields written by parallel nodes."""
    return [*left, *right]


class IngestionState(TypedDict, total=False):
    # --- set at upload -----------------------------------------------------
    lecture_id: str
    run_id: str
    door: InputDoor
    source_language: str
    target_languages: list[str]
    source_path: str
    transcript_path: str | None
    board_image_paths: list[str]

    # --- stage 1 prepare ---------------------------------------------------
    audio_path: str
    duration_ms: int
    frames: list[dict]              # {asset_id, path, captured_at_ms}
    board_region: dict | None       # fixed camera: found once, reused

    # --- stage 2 transcribe ------------------------------------------------
    segments: list[dict]

    # --- stage 3 / 4 board -------------------------------------------------
    board_reads: list[dict]
    visual_facts: list[dict]

    # --- stage 5 reconcile -------------------------------------------------
    moments: list[dict]

    # --- stage 6 lock ------------------------------------------------------
    protected_spans: list[dict]     # {moment_id, token, original}
    sense_decisions: list[dict]     # locked lecture-wide

    # --- stage 7 / 8 -------------------------------------------------------
    translations: dict[str, list[dict]]
    notes: dict[str, dict]

    # --- stage 9 / 10 ------------------------------------------------------
    chunk_count: int
    formula_verdicts: list[dict]    # {original, restored, verified}
    final_status: str               # READY | PARTIAL | FAILED

    # --- carried throughout ------------------------------------------------
    completed_stages: Annotated[list[Stage], merge_lists]
    warnings: Annotated[list[dict], merge_lists]
    capabilities: dict[str, bool]   # has_board, has_visuals, has_timestamps


class ServingState(TypedDict, total=False):
    """One student request. Nothing here is recomputed from the pipeline."""

    lecture_id: str
    user_id: str
    language: str
    intent: str                     # notes | ask | formula | visual | glossary | concept
    question: str | None
    asset_id: str | None
    moment_id: str | None

    persona: str
    directive: str                  # the teaching instruction for this persona

    retrieved: list[dict]
    answer: str
    citations: list[dict]
    grounded: bool
    refusal_reason: str | None

    warnings: Annotated[list[dict], merge_lists]


def new_ingestion_state(**kwargs: Any) -> IngestionState:
    base: IngestionState = {
        "completed_stages": [],
        "warnings": [],
        "capabilities": {},
    }
    base.update(kwargs)  # type: ignore[typeddict-item]
    return base
