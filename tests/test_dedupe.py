from x_monitor.data_layer.dedupe import content_hash, normalize_text


def test_normalize_text():
    assert normalize_text(" hello\n  world ") == "hello world"


def test_content_hash_is_stable():
    first = content_hash("Alice", "Hello   world", "2026-01-01T00:00:00+00:00")
    second = content_hash("@alice", "hello world", "2026-01-01T00:00:00+00:00")
    assert first == second
