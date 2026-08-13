"""Test harness.

Runs on SQLite (aiosqlite) with tables created from ORM metadata — no
database server, no models, no keys. The mock provider drives every model
job, so the full pipeline and every security property is exercised
deterministically.
"""

from __future__ import annotations

import os
import tempfile

# environment BEFORE any app import: Settings is cached at first access
_TMP = tempfile.mkdtemp(prefix="anant-ed-test-")
os.environ.setdefault("JWT_SECRET", "test-secret-key-that-is-long-enough-0123456789")
os.environ.setdefault("MODEL_PROVIDER", "mock")
os.environ.setdefault("STORAGE_PROVIDER", "local")
os.environ["DATA_DIR"] = _TMP
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TMP}/test.db"

import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

from app.core.rate_limit import limiter  # noqa: E402
from app.db.base import Base  # noqa: E402
import app.db.models  # noqa: E402,F401
from app.db import session as db_session  # noqa: E402
from app.main import create_app  # noqa: E402
from app.seeds.students import seed_all  # noqa: E402
from app.seeds.users import CLASS_CODE, STUDENT_PASSWORD, TEACHER  # noqa: E402


@pytest_asyncio.fixture()
async def db_engine(tmp_path):
    engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path}/t.db")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture()
async def sessionmaker_fx(db_engine):
    sm = async_sessionmaker(db_engine, expire_on_commit=False)
    db_session.set_sessionmaker(sm)  # the whole app + runner now use this DB
    yield sm


@pytest_asyncio.fixture()
async def seeded(sessionmaker_fx):
    async with sessionmaker_fx() as db:
        await seed_all(db)
    limiter.reset()
    return sessionmaker_fx


@pytest_asyncio.fixture()
async def client(seeded):
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test/api/v1") as c:
        yield c


async def login(client: AsyncClient, email: str, password: str) -> dict:
    r = await client.post("/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()


@pytest_asyncio.fixture()
async def teacher_headers(client):
    data = await login(client, TEACHER["email"], "anant-ed-demo-teacher")
    return {"Authorization": f"Bearer {data['accessToken']}"}


@pytest_asyncio.fixture()
async def student_headers(client):
    data = await login(client, "ravi@ananted.in", STUDENT_PASSWORD)
    return {"Authorization": f"Bearer {data['accessToken']}"}


@pytest.fixture()
def class_code() -> str:
    return CLASS_CODE


SRT_FIXTURE = """1
00:00:00,000 --> 00:00:42,000
Good morning everyone. Today we study the binary search tree.

2
00:00:42,000 --> 00:01:24,000
In a binary search tree, smaller values go into the left subtree and larger to the right.

3
00:01:24,000 --> 00:02:06,000
Search discards half the tree at every comparison, so the time complexity is O(log n).

4
00:02:06,000 --> 00:02:48,000
To search the tree, always start from the root of the tree and compare the key at each node.

5
00:02:48,000 --> 00:03:30,000
In-order traversal of a binary search tree visits the keys in sorted order.
"""


async def create_transcript_lecture(
    client: AsyncClient, headers: dict, *, title: str = "BST lecture",
    targets: str = '["en","hi"]',
) -> str:
    r = await client.post(
        "/lectures",
        headers=headers,
        data={
            "title": title,
            "classCode": CLASS_CODE,
            "inputDoor": "transcript",
            "sourceLanguage": "en",
            "targetLanguages": targets,
        },
        files={"transcript": ("lecture.srt", SRT_FIXTURE.encode(), "text/plain")},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


@pytest.fixture(autouse=True)
def no_background_pipeline(monkeypatch):
    """Uploads must not race the tests: the pipeline runs only when a test
    calls run_pipeline explicitly."""
    import app.api.routes.lectures as lectures_route
    import app.api.routes.status as status_route

    monkeypatch.setattr(lectures_route, "start_pipeline_task", lambda *a, **k: None)
    monkeypatch.setattr(status_route, "start_pipeline_task", lambda *a, **k: None)
