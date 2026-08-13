"""Provider response cache.

Every provider response is written to data/lectures/{id}/raw/ keyed by a hash
of (method, inputs). Re-running a stage never re-hits a paid or rate-limited
API — on a free tier this is the difference between a working demo and a
throttled one (02-TRD §2.3).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


class ResponseCache:
    def __init__(self, lecture_dir: Path) -> None:
        self.raw_dir = lecture_dir / "raw"
        self.raw_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, method: str, payload: dict) -> Path:
        digest = hashlib.sha256(
            json.dumps({"m": method, "p": payload}, sort_keys=True, default=str).encode()
        ).hexdigest()[:24]
        return self.raw_dir / f"{method}-{digest}.json"

    def get(self, method: str, payload: dict):
        path = self._path(method, payload)
        if path.exists():
            return json.loads(path.read_text())
        return None

    def put(self, method: str, payload: dict, response) -> None:
        self._path(method, payload).write_text(
            json.dumps(response, ensure_ascii=False, default=str)
        )
