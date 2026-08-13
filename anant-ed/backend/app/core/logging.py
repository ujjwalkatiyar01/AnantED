"""Structured JSON logging.

Carries request_id, lecture_id, stage, provider, elapsed_ms where callers set
them. Never logged: tokens, secrets, signed URLs, media bytes, or full question
text (07-SECURITY). A redaction pass drops obviously secret-shaped keys as a
last line of defence against a careless log call.
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

_REDACTED_KEYS = {
    "password", "token", "access_token", "refresh_token", "authorization",
    "jwt", "secret", "api_key", "apikey", "signed_url", "question_text",
}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key in (
                "args", "asctime", "created", "exc_info", "exc_text", "filename",
                "funcName", "levelname", "levelno", "lineno", "module", "msecs",
                "msg", "message", "name", "pathname", "process", "processName",
                "relativeCreated", "stack_info", "thread", "threadName", "taskName",
            ):
                continue
            if key.lower() in _REDACTED_KEYS:
                payload[key] = "[redacted]"
            else:
                payload[key] = value
        if record.exc_info and record.exc_info[0]:
            payload["exc_type"] = record.exc_info[0].__name__
        return json.dumps(payload, default=str, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level.upper())
    # uvicorn access logs duplicate our request logging; quieten them
    logging.getLogger("uvicorn.access").setLevel("WARNING")


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
