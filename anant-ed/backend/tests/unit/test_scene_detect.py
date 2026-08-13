"""Magic-byte validation + (when ffmpeg exists) real frame capture."""

import shutil
import subprocess

import pytest

from app.services.media import looks_like_text, sniff_mime
from app.services.scene_detect import capture_scene_frames


def test_magic_bytes():
    assert sniff_mime(b"\xff\xd8\xff\xe0rest") == "image/jpeg"
    assert sniff_mime(b"\x89PNG\r\n\x1a\nrest") == "image/png"
    assert sniff_mime(b"\x00\x00\x00\x18ftypmp42more") == "video/mp4"
    assert sniff_mime(b"GIF89a") is None  # not on the allowlist


def test_text_sniff():
    assert looks_like_text("hello\nworld".encode())
    assert not looks_like_text(b"bin\x00ary")


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
async def test_capture_at_least_one_frame(tmp_path):
    video = tmp_path / "clip.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=10",
         str(video)],
        check=True, capture_output=True,
    )
    frames = await capture_scene_frames(video, tmp_path / "frames")
    assert len(frames) >= 1
    assert all("captured_at_ms" in f for f in frames)
