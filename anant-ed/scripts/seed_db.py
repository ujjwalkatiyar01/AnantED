#!/usr/bin/env python3
"""Seed the database: one teacher, twelve students, enrollments.

Usage (from anant-ed/backend, venv active, DATABASE_URL set):
    python ../scripts/seed_db.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.db.session import get_sessionmaker  # noqa: E402
from app.seeds.students import seed_all  # noqa: E402


async def main() -> None:
    async with get_sessionmaker()() as db:
        result = await seed_all(db)
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
