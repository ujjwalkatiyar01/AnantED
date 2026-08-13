"""Stage 01 — prepare. ffmpeg: extract audio, capture frames at scene changes,
probe duration. Door A only."""

from __future__ import annotations

import uuid
from pathlib import Path

from app.graph.state import IngestionState
from app.jobs.context import StageContext
from app.db.models.asset import LectureAsset
from app.db.models.lecture import Lecture
from app.services.media import extract_audio, probe_duration_ms
from app.services.scene_detect import capture_scene_frames


async def run(state: IngestionState, ctx: StageContext) -> IngestionState:
    source = Path(state["source_path"])
    work = ctx.lecture_dir / "work"
    work.mkdir(parents=True, exist_ok=True)

    duration_ms = await probe_duration_ms(source)

    audio_path = work / "audio.wav"
    audio_ok = await extract_audio(source, audio_path)

    raw_frames = await capture_scene_frames(source, work / "frames")

    frames: list[dict] = []
    async with ctx.sessionmaker() as db:
        for i, frame in enumerate(raw_frames):
            key = ctx.storage.save_file(Path(frame["path"]))
            asset_id = uuid.uuid4()
            db.add(LectureAsset(
                id=asset_id,
                lecture_id=uuid.UUID(state["lecture_id"]),
                asset_type="BOARD_FRAME",
                storage_key=key,
                mime_type="image/jpeg",
                byte_size=max(1, Path(frame["path"]).stat().st_size),
                captured_at_ms=frame["captured_at_ms"],
                sort_order=i,
            ))
            frames.append({
                "asset_id": str(asset_id),
                "path": frame["path"],
                "captured_at_ms": frame["captured_at_ms"],
            })
        if duration_ms:
            lecture = await db.get(Lecture, uuid.UUID(state["lecture_id"]))
            if lecture:
                lecture.duration_ms = duration_ms
        await db.commit()

    warnings = []
    if not audio_ok:
        warnings.append({"code": "AUDIO_EXTRACT_FAILED", "message": "could not extract audio"})
    if not frames:
        warnings.append({"code": "NO_FRAMES", "message": "no board frames captured"})

    return {
        "audio_path": str(audio_path) if audio_ok else "",
        "duration_ms": duration_ms or 0,
        "frames": frames,
        "board_region": None,
        "warnings": warnings,
    }
