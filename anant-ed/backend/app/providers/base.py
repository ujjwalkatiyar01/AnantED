"""The provider interface.

Every model-backed capability goes through this. Swapping MODEL_PROVIDER between
`mock`, `local` and `gemini` must never require a change anywhere else in the
codebase. If a caller imports a provider directly, that is a bug.

Only four jobs genuinely need judgment: understanding a diagram, resolving an
ambiguous word, writing notes, and answering a question. Everything else in the
pipeline is deterministic code and does not belong here.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Segment:
    start_ms: int
    end_ms: int
    text: str
    confidence: float


@dataclass(frozen=True)
class BoardRead:
    asset_id: str
    text: str
    confidence: float
    formula_latex: str | None
    formula_confidence: float | None


@dataclass(frozen=True)
class VisualFact:
    asset_id: str
    visual_type: str          # diagram | graph | chart | table | text | unknown
    description: str
    confidence: float


@dataclass(frozen=True)
class SenseChoice:
    term: str
    chosen_sense: str
    keep_source_term: bool
    rejected: list[str]
    evidence: str             # why, in one line, shown to the student
    confidence: float


class Provider(ABC):
    """Implemented by mock, local and gemini."""

    name: str

    # --- speech ------------------------------------------------------------
    @abstractmethod
    async def transcribe(self, audio_path: Path, language: str | None) -> list[Segment]: ...

    # --- board -------------------------------------------------------------
    @abstractmethod
    async def read_board(self, image_paths: list[Path]) -> list[BoardRead]: ...

    @abstractmethod
    async def analyze_visual(self, image_path: Path, transcript_hint: str) -> VisualFact: ...

    # --- language ----------------------------------------------------------
    @abstractmethod
    async def translate(self, text: str, source: str, target: str) -> str: ...

    @abstractmethod
    async def resolve_sense(
        self,
        term: str,
        candidates: list[str],
        transcript_context: str,
        board_text: str,
        visual_type: str,
        target_language: str,
    ) -> SenseChoice: ...

    # --- generation --------------------------------------------------------
    @abstractmethod
    async def write_notes(self, moments: list[dict], language: str, directive: str) -> dict: ...

    @abstractmethod
    async def answer(self, question: str, evidence: list[dict], language: str, directive: str) -> dict: ...

    # --- health ------------------------------------------------------------
    @abstractmethod
    async def healthcheck(self) -> dict: ...


class ProviderUnavailable(Exception):
    """Raised on quota, network or model failure.

    Callers must degrade to less content, never to wrong content.
    """
