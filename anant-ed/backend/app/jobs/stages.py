"""Canonical pipeline stages.

This is the single source of truth for stage names and order. The backend writes
progress against these; the frontend status page renders them. Nothing else may
invent a stage name.
"""

from __future__ import annotations

from enum import StrEnum


class InputDoor(StrEnum):
    """How a lecture entered the system. Decides which stages are skipped."""

    VIDEO = "video"
    TRANSCRIPT = "transcript"
    TRANSCRIPT_WITH_BOARDS = "transcript_with_boards"


class Stage(StrEnum):
    PREPARE = "prepare"                    # ffmpeg: audio + scene-change frames
    TRANSCRIBE = "transcribe"              # speech recognition
    READ_BOARD = "read_board"              # OCR + formula extraction
    ANALYZE_VISUAL = "analyze_visual"      # computer vision: diagram/graph/chart
    RECONCILE = "reconcile"                # speech x board -> moments
    FORMULA_GUARD = "formula_guard"        # freeze protected spans
    SENSE_RESOLVE = "sense_resolve"        # decide ambiguous words from the board
    TRANSLATE = "translate"                # 12 languages, spans restored
    WRITE_NOTES = "write_notes"            # per language, per persona
    INDEX_CHUNKS = "index_chunks"          # embed into pgvector
    VERIFY_PUBLISH = "verify_publish"      # formula diff gate -> READY/PARTIAL


#: Stages each input door actually runs, in order.
STAGES_BY_DOOR: dict[InputDoor, tuple[Stage, ...]] = {
    InputDoor.VIDEO: (
        Stage.PREPARE,
        Stage.TRANSCRIBE,
        Stage.READ_BOARD,
        Stage.ANALYZE_VISUAL,
        Stage.RECONCILE,
        Stage.FORMULA_GUARD,
        Stage.SENSE_RESOLVE,
        Stage.TRANSLATE,
        Stage.WRITE_NOTES,
        Stage.INDEX_CHUNKS,
        Stage.VERIFY_PUBLISH,
    ),
    InputDoor.TRANSCRIPT: (
        Stage.RECONCILE,
        Stage.FORMULA_GUARD,
        Stage.SENSE_RESOLVE,
        Stage.TRANSLATE,
        Stage.WRITE_NOTES,
        Stage.INDEX_CHUNKS,
        Stage.VERIFY_PUBLISH,
    ),
    InputDoor.TRANSCRIPT_WITH_BOARDS: (
        Stage.READ_BOARD,
        Stage.ANALYZE_VISUAL,
        Stage.RECONCILE,
        Stage.FORMULA_GUARD,
        Stage.SENSE_RESOLVE,
        Stage.TRANSLATE,
        Stage.WRITE_NOTES,
        Stage.INDEX_CHUNKS,
        Stage.VERIFY_PUBLISH,
    ),
}

#: Stages that may run concurrently once PREPARE has completed.
PARALLEL_AFTER_PREPARE: tuple[Stage, ...] = (
    Stage.TRANSCRIBE,
    Stage.READ_BOARD,
    Stage.ANALYZE_VISUAL,
)

#: Human labels for the teacher's status page. Translated client-side.
STAGE_LABELS: dict[Stage, str] = {
    Stage.PREPARE: "Preparing audio and board frames",
    Stage.TRANSCRIBE: "Transcribing speech",
    Stage.READ_BOARD: "Reading the board",
    Stage.ANALYZE_VISUAL: "Understanding diagrams",
    Stage.RECONCILE: "Matching speech to the board",
    Stage.FORMULA_GUARD: "Protecting formulas and terms",
    Stage.SENSE_RESOLVE: "Resolving word meanings",
    Stage.TRANSLATE: "Translating",
    Stage.WRITE_NOTES: "Writing notes",
    Stage.INDEX_CHUNKS: "Indexing for questions",
    Stage.VERIFY_PUBLISH: "Verifying and publishing",
}
