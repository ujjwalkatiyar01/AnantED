"""Stage 05 — reconcile. Segments ⋈ board states → Moments, deterministically.

Windowing packs consecutive segments into 20-60 second Moments. Each Moment
gets the board read whose capture time falls inside (or nearest to) its span.
Topic labels are a keyword heuristic — honest and checkable, upgraded later by
the Topic Labeller when a judgment provider is configured.

★ This is the first publish point: as soon as Moments exist the lecture flips
to PARTIAL and published_at is written. Students are reading two minutes after
upload; every later stage adds to a live lecture (01-PRD §3).
"""

from __future__ import annotations

import re
import uuid

from app.db.models.moment import LectureMoment
from app.db.models.lecture import Lecture
from app.db.repositories.lecture_repo import publish_partial
from app.graph.state import IngestionState
from app.jobs.context import StageContext

MIN_MS, MAX_MS, TARGET_MS = 20000, 60000, 40000

_STOP = frozenset(
    "the a an and or of to in is are was be for with on at from that this it its "
    "we you i they let us now so if then every each about which where when what".split()
)


def window_segments(segments: list[dict]) -> list[list[dict]]:
    """Pack segments into 20-60s windows. Pure; unit-tested directly."""
    windows: list[list[dict]] = []
    current: list[dict] = []

    def span(group: list[dict]) -> int:
        return group[-1]["end_ms"] - group[0]["start_ms"]

    for seg in sorted(segments, key=lambda s: s["start_ms"]):
        if not current:
            current = [seg]
            continue
        if span(current + [seg]) > MAX_MS or span(current) >= TARGET_MS:
            windows.append(current)
            current = [seg]
        else:
            current.append(seg)
    if current:
        # a too-short tail merges backwards when the merge stays legal
        if windows and span(current) < MIN_MS and span(windows[-1] + current) <= MAX_MS:
            windows[-1].extend(current)
        else:
            windows.append(current)
    return windows


def topic_label(text: str) -> str | None:
    words = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z-]{2,}", text)]
    content = [w for w in words if w not in _STOP]
    if not content:
        return None
    freq: dict[str, int] = {}
    for w in content:
        freq[w] = freq.get(w, 0) + 1
    top = sorted(freq, key=lambda w: (-freq[w], content.index(w)))[:3]
    return " · ".join(top)


def _board_for(window_start: int, window_end: int, reads: list[dict]) -> dict | None:
    inside = [r for r in reads if window_start <= r.get("captured_at_ms", -1) <= window_end]
    if inside:
        return inside[-1]  # the latest board state in the window
    before = [r for r in reads if r.get("captured_at_ms", 10**12) < window_start]
    return before[-1] if before else None


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    segments = state.get("segments", [])
    reads = sorted(state.get("board_reads", []), key=lambda r: r.get("captured_at_ms", 0))
    if not segments:
        return {"moments": [], "final_status": "FAILED",
                "warnings": [{"code": "NO_SEGMENTS", "message": "nothing to reconcile"}]}

    windows = window_segments(segments)

    moments: list[dict] = []
    lecture_uuid = uuid.UUID(state["lecture_id"])
    async with ctx.sessionmaker() as db:
        for i, window in enumerate(windows):
            start = window[0]["start_ms"]
            end = min(window[-1]["end_ms"], start + MAX_MS)
            end = max(end, start + MIN_MS)
            text = " ".join(s["text"] for s in window)
            board = _board_for(start, end, reads)
            first_sentence = re.split(r"(?<=[.!?])\s", text.strip())[0][:300]

            moment_id = uuid.uuid4()
            db.add(LectureMoment(
                id=moment_id,
                lecture_id=lecture_uuid,
                sequence_no=i,
                start_ms=start,
                end_ms=end,
                original_transcript=text,
                ocr_text=board.get("text") if board else None,
                formula_latex=board.get("formula_latex") if board else None,
                topic_label=topic_label(text),
                key_takeaway=first_sentence,
                asset_ids=[board["asset_id"]] if board else [],
            ))
            moments.append({
                "id": str(moment_id), "sequence_no": i,
                "start_ms": start, "end_ms": end,
                "original_transcript": text,
                "ocr_text": board.get("text") if board else None,
                "formula_latex": board.get("formula_latex") if board else None,
                "topic_label": topic_label(text),
                "key_takeaway": first_sentence,
                "asset_ids": [board["asset_id"]] if board else [],
            })

        # capability flags drive which tabs the UI renders
        lecture = await db.get(Lecture, lecture_uuid)
        capabilities = {
            "has_board": bool(reads),
            "has_visuals": bool(state.get("visual_facts")),
            "has_timestamps": bool(state.get("capabilities", {}).get("has_timestamps", True)),
        }
        if lecture:
            lecture.has_board = capabilities["has_board"]
            lecture.has_visuals = capabilities["has_visuals"]
            lecture.has_timestamps = capabilities["has_timestamps"]

        # ★ first publish: students can open the lecture from this commit on
        await publish_partial(db, lecture_uuid)
        await db.commit()

    return {"moments": moments, "capabilities": capabilities}
