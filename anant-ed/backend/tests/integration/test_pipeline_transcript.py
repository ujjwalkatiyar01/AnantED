"""Door B end-to-end on the mock provider: transcript in, everything out."""

from app.jobs.runner import run_pipeline
from tests.conftest import create_transcript_lecture


async def test_transcript_pipeline_end_to_end(client, teacher_headers, student_headers):
    lecture_id = await create_transcript_lecture(client, teacher_headers)
    final = await run_pipeline(lecture_id)
    assert final in ("READY", "PARTIAL")

    # status endpoint reflects done stages and the early publish
    r = await client.get(f"/lectures/{lecture_id}/status", headers=teacher_headers)
    body = r.json()
    assert body["publishedAt"] is not None
    done = {s["key"] for s in body["stages"] if s["state"] == "done"}
    assert {"reconcile", "translate", "write_notes", "index_chunks", "verify_publish"} <= done

    # moments exist with 20-60s spans
    r = await client.get(f"/lectures/{lecture_id}/moments", headers=student_headers,
                         params={"lang": "en"})
    items = r.json()["items"]
    assert items
    for m in items:
        assert 20000 <= m["endMs"] - m["startMs"] <= 60000

    # hindi translation exists and protected terms survived verbatim
    r = await client.get(f"/lectures/{lecture_id}/moments", headers=student_headers,
                         params={"lang": "hi"})
    body = r.json()
    assert body["translationAvailable"]
    root_moment = next(m for m in body["items"] if "root of the tree" in m["originalTranscript"])
    assert root_moment["translatedTranscript"] is not None
    assert "root" in root_moment["translatedTranscript"]  # kept in English
    assert "जड़" not in root_moment["translatedTranscript"]  # never the plant root

    # notes are served (neutral or persona) with attribution
    r = await client.get(f"/lectures/{lecture_id}/notes", headers=student_headers,
                         params={"lang": "en"})
    assert r.status_code == 200
    sections = r.json()["sections"]
    assert sections["overview"]
    assert sections["topicWiseKeyPoints"]
    for topic in sections["topicWiseKeyPoints"]:
        assert topic.get("sourceMomentIds")

    # the sense decision is locked with evidence
    r = await client.get(f"/lectures/{lecture_id}/glossary", headers=student_headers)
    glossary = r.json()["items"]
    root = next((g for g in glossary if g["term"] == "root"), None)
    assert root is not None
    assert root["keptInEnglish"] is True
    assert root["evidence"]
    assert any("जड़" in rej for rej in root["rejected"])


async def test_capability_flags_hide_missing_tabs(client, teacher_headers):
    lecture_id = await create_transcript_lecture(client, teacher_headers, title="No boards")
    await run_pipeline(lecture_id)
    r = await client.get(f"/lectures/{lecture_id}", headers=teacher_headers)
    caps = r.json()["capabilities"]
    assert caps["hasBoard"] is False       # door B has no boards
    assert caps["hasVisuals"] is False
    assert caps["hasTimestamps"] is True   # srt carries timestamps
