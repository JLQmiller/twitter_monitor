from pathlib import Path

from x_monitor.browser_layer.parser import parse_posts_from_html


def test_parse_timeline_fixture():
    html = Path("tests/fixtures/x_timeline_normal_001.html").read_text(encoding="utf-8")
    posts = parse_posts_from_html(html, "alice")

    assert len(posts) == 2
    assert posts[0].post_id == "111"
    assert posts[0].author_handle == "alice"
    assert "NVDA" in posts[0].text
    assert posts[0].url == "https://x.com/alice/status/111"
    assert posts[1].post_id == "222"


def test_empty_page_does_not_crash():
    assert parse_posts_from_html("<html></html>", "alice") == []
