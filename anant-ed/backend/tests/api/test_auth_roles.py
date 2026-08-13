"""Auth behaviour and role boundaries, including the error envelope shape."""

from tests.conftest import create_transcript_lecture, login


async def test_login_and_me(client):
    data = await login(client, "teacher@ananted.in", "anant-ed-demo-teacher")
    assert data["user"]["role"] == "teacher"
    r = await client.get("/auth/me",
                         headers={"Authorization": f"Bearer {data['accessToken']}"})
    assert r.status_code == 200
    assert r.json()["displayName"] == "Dr. Meera Joshi"


async def test_wrong_password_is_envelope_401(client):
    r = await client.post("/auth/login",
                          json={"email": "teacher@ananted.in", "password": "wrong"})
    assert r.status_code == 401
    body = r.json()
    assert body["error"]["code"] == "UNAUTHENTICATED"
    assert "requestId" in body["error"]


async def test_student_me_never_contains_persona(client, student_headers):
    r = await client.get("/auth/me", headers=student_headers)
    body = r.json()
    assert "persona" not in body
    assert "marks" not in body  # students get no profile axes on /auth/me


async def test_student_cannot_create_lecture(client, student_headers):
    r = await client.post(
        "/lectures", headers=student_headers,
        data={"title": "x", "classCode": "CS201", "inputDoor": "transcript",
              "sourceLanguage": "en", "targetLanguages": '["en"]'},
        files={"transcript": ("t.txt", b"hello", "text/plain")},
    )
    assert r.status_code == 403
    assert r.json()["error"]["code"] == "FORBIDDEN"


async def test_no_token_is_401(client):
    r = await client.get("/lectures")
    assert r.status_code == 401


async def test_refresh_rotates_and_revokes(client):
    data = await login(client, "teacher@ananted.in", "anant-ed-demo-teacher")
    old_refresh = data["refreshToken"]
    r = await client.post("/auth/refresh", json={"refreshToken": old_refresh})
    assert r.status_code == 200
    # the old refresh token is now revoked
    r2 = await client.post("/auth/refresh", json={"refreshToken": old_refresh})
    assert r2.status_code == 401


async def test_upload_rejects_wrong_magic_bytes(client, teacher_headers):
    r = await client.post(
        "/lectures", headers=teacher_headers,
        data={"title": "x", "classCode": "CS201", "inputDoor": "video",
              "sourceLanguage": "en", "targetLanguages": '["en"]'},
        files={"media": ("evil.mp4", b"#!/bin/sh\necho pwned", "video/mp4")},
    )
    assert r.status_code == 415
    assert r.json()["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"


async def test_lecture_create_works_for_teacher(client, teacher_headers):
    lecture_id = await create_transcript_lecture(client, teacher_headers)
    assert lecture_id
