from __future__ import annotations

import html
import re
from datetime import datetime
from html.parser import HTMLParser

from x_monitor.data_layer.db import utc_now
from x_monitor.domain.models import RawPost

_STATUS_RE = re.compile(r"/([^/\s]+)/status/(\d+)")
_WS_RE = re.compile(r"\s+")


class _ArticleParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_article = False
        self.article_depth = 0
        self.in_time = False
        self.current: dict | None = None
        self.articles: list[dict] = []

    def handle_starttag(self, tag: str, attrs):
        attrs_dict = dict(attrs)
        if tag == "article" and not self.in_article:
            self.in_article = True
            self.article_depth = 1
            self.current = {"text": [], "links": [], "times": []}
            return
        if not self.in_article or self.current is None:
            return
        self.article_depth += 1
        if tag == "a" and attrs_dict.get("href"):
            self.current["links"].append(attrs_dict["href"])
        if tag == "time":
            self.in_time = True
            if attrs_dict.get("datetime"):
                self.current["times"].append(attrs_dict["datetime"])
        alt = attrs_dict.get("alt")
        if tag == "img" and alt:
            self.current["text"].append(alt)

    def handle_endtag(self, tag: str):
        if not self.in_article:
            return
        if tag == "time":
            self.in_time = False
        self.article_depth -= 1
        if tag == "article" or self.article_depth <= 0:
            if self.current:
                self.articles.append(self.current)
            self.current = None
            self.in_article = False
            self.article_depth = 0

    def handle_data(self, data: str):
        if self.in_article and self.current is not None:
            text = data.strip()
            if text:
                self.current["text"].append(text)


def _clean_text(parts: list[str]) -> str:
    text = " ".join(part for part in parts if part)
    text = html.unescape(text)
    text = _WS_RE.sub(" ", text).strip()
    noisy = {"Reply", "Repost", "Like", "Views", "Translate post", "Show more"}
    tokens = [token for token in text.split(" ") if token not in noisy]
    return _WS_RE.sub(" ", " ".join(tokens)).strip()


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def parse_posts_from_html(html_text: str, handle: str, observed_at: datetime | None = None) -> list[RawPost]:
    observed = observed_at or utc_now()
    parser = _ArticleParser()
    parser.feed(html_text or "")
    posts: list[RawPost] = []
    seen: set[str] = set()
    for article in parser.articles:
        links = article.get("links", [])
        status_link = next((link for link in links if "/status/" in link), None)
        post_id = None
        author_handle = handle.strip().lstrip("@").lower()
        if status_link:
            match = _STATUS_RE.search(status_link)
            if match:
                author_handle = match.group(1).lower()
                post_id = match.group(2)
        text = _clean_text(article.get("text", []))
        if not text and not status_link:
            continue
        dedupe_key = post_id or text
        if dedupe_key in seen:
            continue
        seen.add(dedupe_key)
        url = None
        if status_link:
            url = status_link if status_link.startswith("http") else f"https://x.com{status_link}"
        posts.append(
            RawPost(
                source="x",
                author_handle=author_handle,
                post_id=post_id,
                url=url,
                text=text,
                posted_at=_parse_datetime(next(iter(article.get("times", [])), None)),
                observed_at=observed,
                metrics={},
                raw={"links": links},
            )
        )
    return posts
