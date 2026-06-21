from __future__ import annotations

import asyncio
from datetime import datetime, time

from x_monitor.browser_layer.browser_client import BrowserClient
from x_monitor.browser_layer.browser_executor import BrowserExecutor
from x_monitor.config_layer.service import ConfigService
from x_monitor.data_layer.db import Database, utc_now
from x_monitor.data_layer.repositories import AccountStateRepository, EventRepository
from x_monitor.app.use_cases import DailyBriefUseCase, FetchAccountUseCase


def _in_quiet_hours(value: str, now: datetime) -> bool:
    if not value or "-" not in value:
        return False
    try:
        start_s, end_s = [part.strip() for part in value.split("-", 1)]
        start = time.fromisoformat(start_s)
        end = time.fromisoformat(end_s)
    except ValueError:
        return False
    current = now.time()
    if start <= end:
        return start <= current <= end
    return current >= start or current <= end


class Scheduler:
    def __init__(self, db: Database, browser_executor: BrowserExecutor, browser_client: BrowserClient):
        self.db = db
        self.config = ConfigService(db)
        self.states = AccountStateRepository(db)
        self.events = EventRepository(db)
        self.fetch_use_case = FetchAccountUseCase(db, browser_executor, browser_client)
        self.daily_use_case = DailyBriefUseCase(db)
        self.browser_executor = browser_executor
        self._stop = asyncio.Event()
        self._last_daily_key: str | None = None

    def stop(self) -> None:
        self._stop.set()

    async def loop(self, tick_seconds: int = 30) -> None:
        while not self._stop.is_set():
            try:
                await self.tick()
            except Exception as exc:
                self.events.add_event("error", "scheduler", str(exc))
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=tick_seconds)
            except asyncio.TimeoutError:
                pass

    async def tick(self) -> None:
        settings = self.config.get_all_settings()
        if not settings.get("global_enabled") or not settings.get("risk_acknowledged"):
            return
        now = utc_now()
        if self.browser_executor.is_busy():
            return
        if _in_quiet_hours(str(settings.get("quiet_hours", "")), now):
            return
        due = self.states.list_due_accounts(now, limit=1)
        for account in due:
            await self.fetch_use_case.run(account.handle, trigger_type="scheduled")
        await self._run_daily_if_due(settings, now)

    async def _run_daily_if_due(self, settings: dict, now: datetime) -> None:
        if not settings.get("daily_brief_enabled"):
            return
        target = str(settings.get("daily_brief_time", "08:30"))
        key = f"{now.date().isoformat()} {target}"
        if self._last_daily_key == key:
            return
        try:
            target_hour, target_minute = [int(part) for part in target.split(":", 1)]
        except ValueError:
            return
        if now.hour == target_hour and now.minute >= target_minute:
            await self.daily_use_case.run(trigger_type="scheduled")
            self._last_daily_key = key
