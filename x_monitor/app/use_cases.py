from __future__ import annotations

from datetime import timedelta

from x_monitor.analysis_layer.analyzer import Analyzer
from x_monitor.browser_layer.browser_client import BrowserClient
from x_monitor.browser_layer.browser_executor import BrowserExecutor
from x_monitor.config_layer.service import ConfigService
from x_monitor.data_layer.db import Database, utc_now
from x_monitor.data_layer.repositories import (
    AccountStateRepository,
    EventRepository,
    PostRepository,
    ReportRepository,
    RunRepository,
)
from x_monitor.domain.models import AnalysisReport, FetchResult, LoginResult, LoginStatus, SaveResult


class FetchAccountUseCase:
    def __init__(self, db: Database, browser_executor: BrowserExecutor, browser_client: BrowserClient):
        self.config = ConfigService(db)
        self.runs = RunRepository(db)
        self.posts = PostRepository(db)
        self.states = AccountStateRepository(db)
        self.events = EventRepository(db)
        self.browser_executor = browser_executor
        self.browser_client = browser_client

    async def run(self, handle: str, trigger_type: str = "manual") -> FetchResult:
        run_id = self.runs.start_fetch_run(handle, trigger_type)
        save = SaveResult(0, 0, 0)
        try:
            plan = self.config.build_fetch_plan(handle)
            result = await self.browser_executor.run(
                f"fetch:{plan.handle}",
                lambda: self.browser_client.fetch_account_timeline(plan),
            )
            save = self.posts.save_fetch_result(run_id, result)
            self.runs.finish_fetch_run(run_id, result, save)
            self.states.update_after_fetch(handle, result, save)
            self.events.add_event(
                "info" if result.status == "success" else "warning",
                "fetch",
                f"Fetch {result.status} for @{handle}",
                {"run_id": run_id, "posts_seen": save.posts_seen, "posts_new": save.posts_new},
            )
            return result
        except Exception as exc:
            result = FetchResult(
                handle=handle,
                status="failed",
                posts=[],
                error_code="unknown_error",
                error_message=str(exc),
            )
            self.runs.finish_fetch_run(run_id, result, save)
            self.states.update_after_fetch(handle, result, save)
            self.events.add_event("error", "fetch", str(exc), {"handle": handle, "run_id": run_id})
            return result


class CheckLoginUseCase:
    def __init__(self, db: Database, browser_executor: BrowserExecutor, browser_client: BrowserClient):
        self.events = EventRepository(db)
        self.browser_executor = browser_executor
        self.browser_client = browser_client

    async def run(self) -> LoginStatus:
        status = await self.browser_executor.run("check-login", self.browser_client.check_login)
        self.events.add_event("info", "browser", f"Login check: {status.status}", {"message": status.message})
        return status


class OpenLoginBrowserUseCase:
    def __init__(self, db: Database, browser_executor: BrowserExecutor, browser_client: BrowserClient):
        self.events = EventRepository(db)
        self.browser_executor = browser_executor
        self.browser_client = browser_client

    async def run(self) -> LoginResult:
        if self.browser_executor.is_busy():
            result = LoginResult("busy", "Browser executor is busy. Try again after the current task finishes.")
            self.events.add_event("warning", "browser", result.message)
            return result
        result = await self.browser_executor.run("open-login", self.browser_client.open_login_browser)
        self.events.add_event("info", "browser", result.message, {"status": result.status})
        return result


class DailyBriefUseCase:
    def __init__(self, db: Database):
        self.config = ConfigService(db)
        self.posts = PostRepository(db)
        self.reports = ReportRepository(db)
        self.events = EventRepository(db)
        self.analyzer = Analyzer()

    async def run(self, trigger_type: str = "manual") -> AnalysisReport:
        del trigger_type
        plan = self.config.build_analysis_plan()
        since = utc_now() - timedelta(hours=plan.since_hours)
        posts = self.posts.list_recent_posts(since, plan.max_posts)
        run_id = self.reports.start_analysis_run("daily_brief", plan.model or None, len(posts))
        try:
            report = self.analyzer.daily_brief(posts, model=plan.model or None)
            self.reports.save_report(report, analysis_run_id=run_id)
            self.reports.finish_analysis_run(run_id, "success")
            self.events.add_event("info", "analysis", "Daily brief generated", {"posts": len(posts)})
            return report
        except Exception as exc:
            self.reports.finish_analysis_run(run_id, "failed", str(exc))
            self.events.add_event("error", "analysis", str(exc))
            raise
