from __future__ import annotations

from datetime import datetime

from x_monitor.domain.models import StoredPost


class MarkdownReportRenderer:
    def render_daily(self, structured: dict, posts: list[StoredPost]) -> str:
        lines = [
            f"# X Monitor Daily Brief - {datetime.now().strftime('%Y-%m-%d')}",
            "",
            "## 今日核心摘要",
            "",
            structured.get("summary", "暂无摘要。"),
            "",
            "## 高频关键词",
            "",
        ]
        keywords = structured.get("top_keywords", [])
        lines.extend([f"- {word}: {count}" for word, count in keywords[:10]] or ["- 暂无"])
        lines.extend(["", "## 高频 Ticker", ""])
        tickers = structured.get("top_tickers", [])
        lines.extend([f"- {ticker}: {count}" for ticker, count in tickers[:10]] or ["- 暂无"])
        lines.extend(["", "## 账号更新数量", ""])
        by_account = structured.get("posts_by_account", {})
        lines.extend([f"- @{handle}: {count}" for handle, count in by_account.items()] or ["- 暂无"])
        lines.extend(["", "## 需要继续跟踪的问题", ""])
        lines.extend([f"- {item}" for item in structured.get("questions", [])] or ["- 暂无"])
        lines.extend(["", "## 来源帖子", ""])
        for post in posts[:50]:
            url = f" [{post.url}]({post.url})" if post.url else ""
            lines.append(f"- `{post.id}` @{post.author_handle}:{url} {post.text[:240]}")
        if not posts:
            lines.append("- 暂无新增帖子")
        return "\n".join(lines) + "\n"
