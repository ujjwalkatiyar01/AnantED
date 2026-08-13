"""Guards the claim: retrieval never crosses lecture_id."""

from app.jobs.runner import run_pipeline
from tests.conftest import CLASS_CODE, create_transcript_lecture

PHYSICS_SRT = """1
00:00:00,000 --> 00:00:42,000
Today we study photosynthesis, where chlorophyll captures sunlight energy.

2
00:00:42,000 --> 00:01:24,000
The chloroplast converts carbon dioxide and water into glucose and oxygen.
"""


async def test_retrieval_is_lecture_scoped(client, teacher_headers, student_headers):
    bst_id = await create_transcript_lecture(client, teacher_headers, title="BST")
    await run_pipeline(bst_id)

    r = await client.post(
        "/lectures", headers=teacher_headers,
        data={"title": "Biology", "classCode": CLASS_CODE, "inputDoor": "transcript",
              "sourceLanguage": "en", "targetLanguages": '["en"]'},
        files={"transcript": ("bio.srt", PHYSICS_SRT.encode(), "text/plain")},
    )
    bio_id = r.json()["id"]
    await run_pipeline(bio_id)

    # ask the BIOLOGY lecture a BST question: it must not answer from the
    # BST lecture's chunks — refusal, or citations only from the bio lecture
    r = await client.post(
        f"/lectures/{bio_id}/ask", headers=student_headers,
        json={"question": "What is the time complexity of binary search tree lookup?",
              "language": "en"},
    )
    body = r.json()
    assert r.status_code == 200
    if body["grounded"]:
        bio_moments = {
            m["id"] for m in (await client.get(
                f"/lectures/{bio_id}/moments", headers=student_headers
            )).json()["items"]
        }
        for citation in body["citations"]:
            assert citation["momentId"] in bio_moments
        assert "O(log n)" not in body["answer"]
    else:
        assert body["refusalReason"]


async def test_answer_on_right_lecture_is_grounded(client, teacher_headers, student_headers):
    bst_id = await create_transcript_lecture(client, teacher_headers, title="BST2")
    await run_pipeline(bst_id)
    r = await client.post(
        f"/lectures/{bst_id}/ask", headers=student_headers,
        json={"question": "Why does search discard half the tree at each comparison?",
              "language": "en"},
    )
    body = r.json()
    assert body["grounded"] is True
    assert body["citations"]
