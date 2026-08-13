"""Frame capture at scene changes, not intervals.

A lecture board changes rarely; interval sampling wastes 90% of frames on
duplicates and can miss the one frame between wipes. ffmpeg's scene filter
emits a frame only when the picture actually changes.
"""

from __future__ import annotations

import asyncio
import re
from pathlib import Path

from app.core.config import get_settings
from app.services.media import probe_duration_ms


async def capture_scene_frames(video_path: Path, out_dir: Path) -> list[dict]:
    """Returns [{path, captured_at_ms}] capped at MAX_FRAMES.

    Guarantees at least one frame. That guarantee is not defensive padding: the
    product's own design says the camera never moves, so a lecture where the
    professor writes slowly can legitimately produce *zero* scene changes. With
    no fallback, such a lecture would silently lose its board — and the board is
    what the Sense Resolver reads.
    """
    s = get_settings()
    out_dir.mkdir(parents=True, exist_ok=True)

    proc = await asyncio.create_subprocess_exec(
        s.FFMPEG_BIN, "-y", "-i", str(video_path),
        "-vf", f"select='gt(scene,{s.SCENE_THRESHOLD})',showinfo",
        "-vsync", "vfr", "-frame_pts", "1",
        str(out_dir / "frame_%04d.jpg"),
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    _, err = await proc.communicate()

    # showinfo logs pts_time per emitted frame, in order
    times_s = [float(m) for m in re.findall(r"pts_time:\s*([0-9.]+)", err.decode(errors="ignore"))]
    frames = sorted(out_dir.glob("frame_*.jpg"))

    result = [
        {"path": str(f), "captured_at_ms": int(times_s[i] * 1000) if i < len(times_s) else 0}
        for i, f in enumerate(frames[: s.MAX_FRAMES])
    ]

    if not result:
        # Probe the real duration. Seeking to a guessed timestamp past the end
        # of a short clip yields no frame at all, which is how a fallback that
        # is supposed to be unconditional silently produces nothing.
        duration_ms = await probe_duration_ms(video_path)
        midpoint_s = (duration_ms / 2000) if duration_ms else 0.0

        mid = out_dir / "frame_mid.jpg"
        proc = await asyncio.create_subprocess_exec(
            s.FFMPEG_BIN, "-y", "-ss", f"{midpoint_s:.3f}", "-i", str(video_path),
            "-frames:v", "1", str(mid),
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.communicate()

        if not mid.exists():
            # Last resort: the very first frame, which always exists in a
            # decodable file.
            proc = await asyncio.create_subprocess_exec(
                s.FFMPEG_BIN, "-y", "-i", str(video_path), "-frames:v", "1", str(mid),
                stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.communicate()
            midpoint_s = 0.0

        if mid.exists():
            result = [{"path": str(mid), "captured_at_ms": int(midpoint_s * 1000)}]
    return result
