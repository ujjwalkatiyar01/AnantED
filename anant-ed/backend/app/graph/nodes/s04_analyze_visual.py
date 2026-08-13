"""Stage 04 — analyze_visual. Figure type and structure per board image.
Provider failure degrades to an OCR-derived summary marked degraded — less
content, never wrong content."""

from __future__ import annotations

import uuid
from pathlib import Path

from app.db.models.asset import LectureAsset
from app.graph.state import IngestionState
from app.jobs.context import StageContext
from app.providers.base import ProviderUnavailable


def _transcript_near(segments: list[dict], at_ms: int, window_ms: int = 60000) -> str:
    near = [
        s["text"] for s in segments
        if s["start_ms"] <= at_ms + window_ms and s["end_ms"] >= at_ms - window_ms
    ]
    return " ".join(near)[:600]


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    frames = state.get("frames", [])
    segments = state.get("segments", [])
    reads_by_asset = {r["asset_id"]: r for r in state.get("board_reads", [])}

    facts: list[dict] = []
    warnings: list[dict] = []
    async with ctx.sessionmaker() as db:
        for frame in frames:
            hint = _transcript_near(segments, frame["captured_at_ms"])
            payload = {"path": frame["path"], "hint": hint}
            cached = ctx.cache.get("analyze_visual", payload)
            if cached is not None:
                fact = cached
            else:
                try:
                    vf = await ctx.provider.analyze_visual(Path(frame["path"]), hint)
                    fact = {
                        "asset_id": frame["asset_id"],
                        "captured_at_ms": frame["captured_at_ms"],
                        "visual_type": vf.visual_type,
                        "description": vf.description,
                        "confidence": vf.confidence,
                        "degraded": False,
                    }
                except ProviderUnavailable:
                    read = reads_by_asset.get(frame["asset_id"], {})
                    fact = {
                        "asset_id": frame["asset_id"],
                        "captured_at_ms": frame["captured_at_ms"],
                        "visual_type": "unknown",
                        "description": f"OCR-derived summary (degraded): {read.get('text', '')[:200]}",
                        "confidence": 0.3,
                        "degraded": True,
                    }
                    warnings.append({"code": "VISION_DEGRADED", "message": "vision provider unavailable"})
                ctx.cache.put("analyze_visual", payload, fact)

            asset = await db.get(LectureAsset, uuid.UUID(frame["asset_id"]))
            if asset:
                asset.visual_type = fact["visual_type"]
                asset.visual_description = fact["description"]
            facts.append(fact)
        await db.commit()

    return {"visual_facts": facts, "warnings": warnings}
