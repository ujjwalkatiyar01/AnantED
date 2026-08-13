"""Guards the claim: honesty. Out-of-lecture question → refusal as a 200."""

from app.jobs.runner import run_pipeline
from tests.conftest import create_transcript_lecture


async def test_out_of_lecture_question_refuses(client, teacher_headers, student_headers):
    lecture_id = await create_transcript_lecture(client, teacher_headers)
    await run_pipeline(lecture_id)

    r = await client.post(
        f"/lectures/{lecture_id}/ask", headers=student_headers,
        json={"question": "Who won the cricket world cup and what is the capital of France?",
              "language": "en"},
    )
    assert r.status_code == 200  # a refusal is a correct outcome, not an error
    body = r.json()
    assert body["grounded"] is False
    assert body["refusalReason"] == "NO_SUFFICIENT_EVIDENCE"
    assert body["citations"] == []
    assert isinstance(body["lectureCovers"], list)


async def test_hindi_refusal_text(client, teacher_headers, student_headers):
    lecture_id = await create_transcript_lecture(client, teacher_headers, title="BST hi")
    await run_pipeline(lecture_id)
    r = await client.post(
        f"/lectures/{lecture_id}/ask", headers=student_headers,
        json={"question": "France ki rajdhani kya hai aur cricket kisne jeeta?",
              "language": "hi"},
    )
    body = r.json()
    if not body["grounded"]:
        assert "उत्तर नहीं" in body["answer"]


async def test_question_log_is_anonymous_for_teacher(client, teacher_headers, student_headers):
    lecture_id = await create_transcript_lecture(client, teacher_headers, title="BST3")
    await run_pipeline(lecture_id)
    await client.post(
        f"/lectures/{lecture_id}/ask", headers=student_headers,
        json={"question": "what is a tree?", "language": "en"},
    )
    r = await client.get(f"/lectures/{lecture_id}/questions", headers=teacher_headers)
    items = r.json()["items"]
    assert items
    for q in items:
        assert "userId" not in q and "displayName" not in q
