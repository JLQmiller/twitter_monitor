from __future__ import annotations

import re
from collections import Counter, defaultdict

from x_monitor.domain.models import StoredPost

_WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]{2,}")
_TICKER_RE = re.compile(r"\$?([A-Z]{2,6})(?:\b|[^\w])")
_STOP = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "this",
    "that",
    "you",
    "are",
    "have",
    "not",
    "but",
    "all",
    "was",
    "will",
}


class RuleAnalyzer:
    def analyze(self, posts: list[StoredPost]) -> dict:
        words: Counter[str] = Counter()
        tickers: Counter[str] = Counter()
        by_account: dict[str, int] = defaultdict(int)
        for post in posts:
            by_account[post.author_handle] += 1
            for word in _WORD_RE.findall(post.text):
                lower = word.lower()
                if lower not in _STOP:
                    words[lower] += 1
            for ticker in _TICKER_RE.findall(post.text):
                if ticker.upper() not in {"THE", "AND", "FOR", "THIS", "THAT"}:
                    tickers[ticker.upper()] += 1
        return {
            "summary": f"过去窗口内共收集 {len(posts)} 条帖子，来自 {len(by_account)} 个账号。",
            "top_keywords": words.most_common(20),
            "top_tickers": tickers.most_common(20),
            "posts_by_account": dict(sorted(by_account.items())),
            "sentiment": "unclear",
            "top_items": [
                {
                    "title": "规则分析摘要",
                    "why_it_matters": "这是本地规则分析生成的占位摘要，可在配置 LLM 后升级为更完整投研判断。",
                    "related_assets": [ticker for ticker, _ in tickers.most_common(5)],
                    "direction": "unclear",
                    "confidence": "low",
                    "source_post_ids": [post.id for post in posts[:10]],
                }
            ],
            "watchlist": [ticker for ticker, _ in tickers.most_common(10)],
            "risks": [],
            "questions": [],
        }
