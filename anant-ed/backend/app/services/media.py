"""ffmpeg wrappers: probe duration, extract audio. Upload validation by magic
bytes lives here too — the MIME header is client-controlled and is only a
first filter, never the decision."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from app.core.config import get_settings

# magic-byte prefixes -> canonical mime
_MAGIC = [
    (b"\x1aE\xdf\xa3", "video/webm"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
]

VIDEO_MIMES = {"video/mp4", "video/webm", "video/quicktime"}
IMAGE_MIMES = {"image/jpeg", "image/png"}


def sniff_mime(head: bytes) -> str | None:
    for prefix, mime in _MAGIC:
        if head.startswith(prefix):
            return mime
    # ISO-BMFF (mp4/mov): 'ftyp' at offset 4
    if len(head) >= 12 and head[4:8] == b"ftyp":
        return "video/quicktime" if head[8:12] in (b"qt  ",) else "video/mp4"
    return None


def looks_like_text(head: bytes) -> bool:
    """Transcript files: must decode as UTF-8-ish and contain no NUL bytes."""
    if b"\x00" in head:
        return False
    try:
        head.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


async def _run(cmd: list[str]) -> tuple[int, bytes, bytes]:
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    out, err = await proc.communicate()
    return proc.returncode or 0, out, err


async def probe_duration_ms(video_path: Path) -> int | None:
    s = get_settings()
    code, out, _ = await _run([
        s.FFPROBE_BIN, "-v", "quiet", "-print_format", "json",
        "-show_format", str(video_path),
    ])
    if code != 0:
        return None
    try:
        return int(float(json.loads(out)["format"]["duration"]) * 1000)
    except (KeyError, ValueError, json.JSONDecodeError):
        return None


async def extract_audio(video_path: Path, out_path: Path) -> bool:
    s = get_settings()
    code, _, _ = await _run([
        s.FFMPEG_BIN, "-y", "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", "16000", str(out_path),
    ])
    return code == 0 and out_path.exists()
