"""Parse .srt / .vtt / .txt into timestamped segments.

Door B and C enter here. Plain .txt has no timestamps, so segments are synthetic
(evenly spaced) and the lecture's has_timestamps capability stays False.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_TS = re.compile(
    r"(?:(\d{1,2}):)?(\d{1,2}):(\d{2})[.,](\d{3})\s*-->\s*(?:(\d{1,2}):)?(\d{1,2}):(\d{2})[.,](\d{3})"
)
_SYNTHETIC_SEGMENT_MS = 30000


@dataclass(frozen=True)
class ParsedSegment:
    start_ms: int
    end_ms: int
    text: str


def _ms(h: str | None, m: str, s: str, ms: str) -> int:
    return (int(h or 0) * 3600 + int(m) * 60 + int(s)) * 1000 + int(ms)


def parse_transcript(raw: str, filename: str = "") -> tuple[list[ParsedSegment], bool]:
    """Returns (segments, has_timestamps)."""
    lower = filename.lower()
    if lower.endswith((".srt", ".vtt")) or "-->" in raw:
        return _parse_timed(raw), True
    return _parse_plain(raw), False


def _parse_timed(raw: str) -> list[ParsedSegment]:
    segments: list[ParsedSegment] = []
    blocks = re.split(r"\n\s*\n", raw.replace("\r\n", "\n"))
    for block in blocks:
        match = _TS.search(block)
        if not match:
            continue
        g = match.groups()
        start, end = _ms(g[0], g[1], g[2], g[3]), _ms(g[4], g[5], g[6], g[7])
        lines = [
            ln.strip() for ln in block[match.end():].splitlines()
            if ln.strip() and not ln.strip().isdigit()
        ]
        text = " ".join(lines).strip()
        if text and end > start:
            segments.append(ParsedSegment(start, end, text))
    segments.sort(key=lambda s: s.start_ms)
    return segments


def _parse_plain(raw: str) -> list[ParsedSegment]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n|\n", raw) if p.strip()]
    segments = []
    cursor = 0
    for p in paragraphs:
        # scale duration roughly with length, inside the 20-60s moment window
        duration = min(55000, max(21000, len(p) * 60))
        segments.append(ParsedSegment(cursor, cursor + duration, p))
        cursor += duration
    return segments
