"""429 with Retry-After once QA_PER_MINUTE is exhausted."""

from app.core.config import get_settings
from app.jobs.runner import run_pipeline
from tests.conftest import create_transcript_lecture


async def test_qa_rate_limit(client, teacher_headers, student_headers):
    lecture_id = await create_transcript_lecture(client, teacher_headers)
    await run_pipeline(lecture_id)

    limit = get_settings().QA_PER_MINUTE
    last = None
    for _ in range(limit + 1):
        last = await client.post(
            f"/lectures/{lecture_id}/ask", headers=student_headers,
            json={"question": "what is a tree?", "language": "en"},
        )
    assert last is not None
    assert last.status_code == 429
    assert last.json()["error"]["code"] == "RATE_LIMITED"
    assert "Retry-After" in last.headers
