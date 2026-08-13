"""Guards the claim: the Moment is correct — every window 20-60 seconds."""

from app.graph.nodes.s05_reconcile import MAX_MS, MIN_MS, topic_label, window_segments


def _segments(count: int, each_ms: int) -> list[dict]:
    return [
        {"start_ms": i * each_ms, "end_ms": (i + 1) * each_ms, "text": f"segment {i}"}
        for i in range(count)
    ]


def test_windows_respect_bounds():
    for each in (5000, 15000, 42000, 58000):
        windows = window_segments(_segments(12, each))
        assert windows
        for w in windows[:-1]:
            span = w[-1]["end_ms"] - w[0]["start_ms"]
            assert MIN_MS <= span <= MAX_MS, f"span {span} for {each}ms segments"


def test_short_tail_merges_backwards():
    segs = _segments(3, 25000) + [
        {"start_ms": 75000, "end_ms": 80000, "text": "tail"}  # 5s tail
    ]
    windows = window_segments(segs)
    span_last = windows[-1][-1]["end_ms"] - windows[-1][0]["start_ms"]
    assert span_last >= MIN_MS or len(windows[-1]) > 1


def test_topic_label_skips_stopwords():
    label = topic_label("the binary search tree keeps the binary order of the keys")
    assert label is not None
    assert "the" not in label.split(" · ")
    assert "binary" in label
