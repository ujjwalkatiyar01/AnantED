"""Door A end-to-end: a real (tiny, generated) mp4 through prepare, with the
mock provider supplying the model judgments."""

import shutil
import subprocess

import pytest

from app.jobs.runner import run_pipeline

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg required")


def _tiny_mp4(tmp_path) -> bytes:
    video = tmp_path / "demo.mp4"
    subprocess.run(
        ["ffmpeg", "-y",
         "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=10",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
         "-shortest", str(video)],
        check=True, capture_output=True,
    )
    return video.read_bytes()


async def test_video_pipeline_end_to_end(client, teacher_headers, student_headers, tmp_path):
    r = await client.post(
        "/lectures", headers=teacher_headers,
        data={"title": "BST on video", "classCode": "CS201", "inputDoor": "video",
              "sourceLanguage": "en", "targetLanguages": '["en","hi"]'},
        files={"media": ("demo.mp4", _tiny_mp4(tmp_path), "video/mp4")},
    )
    assert r.status_code == 201, r.text
    lecture_id = r.json()["id"]

    final = await run_pipeline(lecture_id)
    assert final in ("READY", "PARTIAL")

    r = await client.get(f"/lectures/{lecture_id}", headers=teacher_headers)
    body = r.json()
    assert body["momentsCount"] > 0
    assert body["capabilities"]["hasBoard"] is True     # frames were captured + read
    assert body["quality"]["sensesLocked"] >= 1         # 'root' resolved from the board

    # student can ask and gets a grounded answer with citations
    r = await client.post(
        f"/lectures/{lecture_id}/ask", headers=student_headers,
        json={"question": "Why is binary search fast?", "language": "en"},
    )
    assert r.status_code == 200
    answer = r.json()
    assert answer["grounded"] is True
    assert answer["citations"]
