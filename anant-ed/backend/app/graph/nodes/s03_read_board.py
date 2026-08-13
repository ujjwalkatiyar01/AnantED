"""Stage 03 — read_board. OCR + formula extraction over captured frames (or
uploaded board photos on door C). Low-confidence reads become quality flags,
not fabricated text."""

from __future__ import annotations

import uuid
from pathlib import Path

from app.db.models.asset import LectureAsset
from app.db.models.quality_flag import QualityFlag
from app.graph.state import IngestionState
from app.jobs.context import StageContext

LOW_CONFIDENCE = 0.6


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    frames = state.get("frames", [])
    if not frames:
        return {"board_reads": [], "warnings": [{"code": "NO_BOARDS", "message": "nothing to read"}]}

    paths = [Path(f["path"]) for f in frames]
    payload = {"paths": [str(p) for p in paths]}
    cached = ctx.cache.get("read_board", payload)
    if cached is not None:
        reads = cached
    else:
        raw = await ctx.provider.read_board(paths)
        # provider keys reads by path; map back to real asset ids by position
        reads = []
        for frame, r in zip(frames, raw):
            reads.append({
                "asset_id": frame["asset_id"],
                "captured_at_ms": frame["captured_at_ms"],
                "text": r.text,
                "confidence": r.confidence,
                "formula_latex": r.formula_latex,
                "formula_confidence": r.formula_confidence,
            })
        ctx.cache.put("read_board", payload, reads)

    unreadable = 0
    async with ctx.sessionmaker() as db:
        for r in reads:
            asset = await db.get(LectureAsset, uuid.UUID(r["asset_id"]))
            if asset:
                asset.ocr_text = r["text"]
                asset.ocr_confidence = r["confidence"]
                asset.formula_latex = r["formula_latex"]
                asset.formula_confidence = r["formula_confidence"]
            if r["confidence"] < LOW_CONFIDENCE:
                unreadable += 1
        if unreadable:
            db.add(QualityFlag(
                lecture_id=uuid.UUID(state["lecture_id"]),
                stage="read_board",
                code="OCR_LOW_CONFIDENCE",
                severity="warning",
                message=f"{unreadable} of {len(reads)} boards unreadable",
            ))
        await db.commit()

    warnings = []
    if unreadable:
        warnings.append({
            "code": "OCR_LOW_CONFIDENCE",
            "message": f"{unreadable} of {len(reads)} boards unreadable",
        })
    return {"board_reads": reads, "warnings": warnings}
