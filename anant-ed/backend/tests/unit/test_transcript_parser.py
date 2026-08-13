from app.services.transcript_parser import parse_transcript

SRT = """1
00:00:00,000 --> 00:00:30,000
Hello class.

2
00:00:30,000 --> 00:01:05,500
Today we study trees.
"""


def test_srt_parses_with_timestamps():
    segments, has_ts = parse_transcript(SRT, "lecture.srt")
    assert has_ts
    assert len(segments) == 2
    assert segments[0].start_ms == 0 and segments[0].end_ms == 30000
    assert segments[1].end_ms == 65500
    assert segments[1].text == "Today we study trees."


def test_plain_text_gets_synthetic_times():
    segments, has_ts = parse_transcript("First paragraph.\n\nSecond paragraph.", "notes.txt")
    assert not has_ts
    assert len(segments) == 2
    for s in segments:
        assert 20000 <= (s.end_ms - s.start_ms) <= 60000


def test_vtt_arrow_detected_without_extension():
    segments, has_ts = parse_transcript(SRT, "")
    assert has_ts and segments
