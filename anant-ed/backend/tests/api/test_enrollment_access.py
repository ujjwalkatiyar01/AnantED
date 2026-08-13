"""Guards the claim: a student cannot open another class — and cannot even
learn it exists (404, never 403)."""

from app.jobs.runner import run_pipeline
from tests.conftest import create_transcript_lecture, login


async def test_unpublished_lecture_is_404_for_student(client, teacher_headers, student_headers):
    lecture_id = await create_transcript_lecture(client, teacher_headers)
    r = await client.get(f"/lectures/{lecture_id}", headers=student_headers)
    assert r.status_code == 404  # not published yet


async def test_enrolled_student_sees_published_lecture(client, teacher_headers, student_headers):
    lecture_id = await create_transcript_lecture(client, teacher_headers)
    await run_pipeline(lecture_id)
    r = await client.get(f"/lectures/{lecture_id}", headers=student_headers)
    assert r.status_code == 200
    assert r.json()["processingStatus"] in ("READY", "PARTIAL")


async def test_unenrolled_student_gets_404_not_403(client, teacher_headers, seeded):
    lecture_id = await create_transcript_lecture(client, teacher_headers)
    await run_pipeline(lecture_id)

    # remove Kunal's enrollment, then he must see 404 — not 403
    async with seeded() as db:
        from sqlalchemy import update
        from app.db.models.enrollment import Enrollment
        from app.db.models.user import User
        from sqlalchemy import select
        kunal = (await db.execute(select(User).where(User.email == "kunal@ananted.in"))).scalar_one()
        await db.execute(update(Enrollment).where(Enrollment.student_id == kunal.id)
                         .values(active=False))
        await db.commit()

    data = await login(client, "kunal@ananted.in", "anant-ed-demo-student")
    headers = {"Authorization": f"Bearer {data['accessToken']}"}
    r = await client.get(f"/lectures/{lecture_id}", headers=headers)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"

    # and the lecture list is empty rather than erroring
    r = await client.get("/lectures", headers=headers)
    assert r.status_code == 200
    assert r.json()["items"] == []


async def test_class_sheet_is_teacher_only(client, student_headers, class_code):
    r = await client.get(f"/classes/{class_code}/students", headers=student_headers)
    assert r.status_code == 403


async def test_class_sheet_shows_personas_to_teacher(client, teacher_headers, class_code):
    r = await client.get(f"/classes/{class_code}/students", headers=teacher_headers)
    assert r.status_code == 200
    items = r.json()["items"]
    assert len(items) == 12
    ravi = next(s for s in items if s["displayName"] == "Ravi Sharma")
    assert ravi["persona"] == "hidden_gem"


async def test_student_profile_omits_persona(client, student_headers):
    r = await client.get("/students/me/profile", headers=student_headers)
    assert r.status_code == 200
    assert "persona" not in r.json()
