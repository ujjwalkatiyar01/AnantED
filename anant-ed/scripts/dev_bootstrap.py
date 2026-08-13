#!/usr/bin/env python3
"""Bring up a working database with no Postgres and no Docker.

Creates every table from the ORM metadata and seeds the demo class. Use this
to develop the frontend or rehearse a flow on a laptop that has no database
server — MODEL_PROVIDER=mock means no keys are needed either.

This is NOT the production path. Postgres + `alembic upgrade head` is, because
pgvector's HNSW index and the SQL CHECK constraints only exist there. On SQLite
retrieval falls back to an in-Python cosine with identical semantics.

    python scripts/dev_bootstrap.py
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.db.base import Base  # noqa: E402
import app.db.models  # noqa: E402,F401  (registers all 14 tables)
from app.db.session import get_engine, get_sessionmaker  # noqa: E402
from app.seeds.students import seed_all  # noqa: E402


async def main() -> None:
    engine = get_engine()
    if engine.dialect.name == "postgresql":
        print("Postgres detected — use `alembic upgrade head`, not this script.")
        return

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print(f"✓ {len(Base.metadata.tables)} tables created")

    async with get_sessionmaker()() as db:
        result = await seed_all(db)
    print(f"✓ {result}")
    print("\nSign in as:")
    print("  teacher@ananted.in / anant-ed-demo-teacher")
    print("  ravi@ananted.in    / anant-ed-demo-student")


if __name__ == "__main__":
    asyncio.run(main())
