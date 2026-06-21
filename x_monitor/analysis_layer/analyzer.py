from __future__ import annotations

from x_monitor.analysis_layer.renderer import MarkdownReportRenderer
from x_monitor.analysis_layer.rule_analyzer import RuleAnalyzer
from x_monitor.domain.models import AnalysisReport, StoredPost


class Analyzer:
    def __init__(self):
        self.rule_analyzer = RuleAnalyzer()
        self.renderer = MarkdownReportRenderer()

    def daily_brief(self, posts: list[StoredPost], model: str | None = None) -> AnalysisReport:
        structured = self.rule_analyzer.analyze(posts)
        markdown = self.renderer.render_daily(structured, posts)
        return AnalysisReport(
            report_type="daily_brief",
            title="X Monitor Daily Brief",
            markdown=markdown,
            structured=structured,
            source_post_ids=[post.id for post in posts],
            model=model or None,
            prompt_version="rule_analyzer_v1",
        )
