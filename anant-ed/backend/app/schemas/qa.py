from __future__ import annotations

from pydantic import Field, field_validator

from app.core.languages import CODES, is_supported
from app.schemas.common import CamelModel


class AskRequest(CamelModel):
    """Stateless: no history field exists, deliberately (06-API-CONTRACT §10)."""

    question: str = Field(min_length=1, max_length=2000)
    language: str = "en"
    detail: str = "simple"
    intent: str | None = None

    @field_validator("language")
    @classmethod
    def _lang(cls, v: str) -> str:
        if not is_supported(v):
            raise ValueError(f"language must be one of {', '.join(CODES)}")
        return v

    @field_validator("detail")
    @classmethod
    def _detail(cls, v: str) -> str:
        if v not in ("simple", "detailed"):
            raise ValueError("detail must be simple or detailed")
        return v
