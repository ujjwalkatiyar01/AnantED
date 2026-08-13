"""What every stage node receives besides the state.

Nodes stay pure functions of (state, ctx) — they never construct providers,
sessions or storage themselves, which is what keeps them testable and lets
the orchestration layer be swapped or deleted (02-TRD, risk R4).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings
from app.providers.base import Provider
from app.providers.cache import ResponseCache
from app.services.storage import LocalStorage


@dataclass
class StageContext:
    sessionmaker: async_sessionmaker[AsyncSession]
    provider: Provider
    storage: LocalStorage
    settings: Settings
    cache: ResponseCache
    lecture_dir: Path
