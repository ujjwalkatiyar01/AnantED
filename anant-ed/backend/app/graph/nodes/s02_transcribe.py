"""Stage 02 — transcribe. Provider-backed; responses cached so a re-run never
re-hits a model."""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from app.graph.state import IngestionState
from app.jobs.context import StageContext


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    payload = {"audio": state.get("audio_path", ""), "lang": state.get("source_language")}
    cached = ctx.cache.get("transcribe", payload)
    if cached is not None:
        return {"segments": cached}

    segments = await ctx.provider.transcribe(
        Path(state.get("audio_path", "")), state.get("source_language")
    )
    result = [asdict(s) for s in segments]
    ctx.cache.put("transcribe", payload, result)
    return {"segments": result}
