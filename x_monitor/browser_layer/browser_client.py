from __future__ import annotations

import os
from pathlib import Path

from x_monitor.browser_layer.login import detect_login_status
from x_monitor.browser_layer.timeline import collect_timeline_posts
from x_monitor.domain.models import FetchPlan, FetchResult, LoginResult, LoginStatus


class BrowserClient:
    def __init__(self, default_profile_dir: str = "./data/chrome-profile-x"):
        self.default_profile_dir = default_profile_dir
        self._login_playwright = None
        self._login_context = None

    async def _launch_context(self, profile_dir: str, timeout_ms: int):
        from playwright.async_api import async_playwright

        Path(profile_dir).mkdir(parents=True, exist_ok=True)
        playwright = await async_playwright().start()
        channel = os.getenv("X_MONITOR_CHROME_CHANNEL", "chrome")
        try:
            context = await playwright.chromium.launch_persistent_context(
                profile_dir,
                channel=channel,
                headless=False,
                timeout=timeout_ms,
                viewport={"width": 1280, "height": 900},
            )
        except Exception:
            if channel == "chromium":
                await playwright.stop()
                raise
            context = await playwright.chromium.launch_persistent_context(
                profile_dir,
                headless=False,
                timeout=timeout_ms,
                viewport={"width": 1280, "height": 900},
            )
        return playwright, context

    async def open_login_browser(self) -> LoginResult:
        if self._login_context is not None:
            try:
                page = self._login_context.pages[0] if self._login_context.pages else await self._login_context.new_page()
                await page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=45000)
                return LoginResult("opened", "Login browser is already open on the Mac mini.")
            except Exception:
                self._login_context = None
        try:
            self._login_playwright, self._login_context = await self._launch_context(self.default_profile_dir, 45000)
            page = self._login_context.pages[0] if self._login_context.pages else await self._login_context.new_page()
            await page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=45000)
            return LoginResult("opened", "Chrome opened on the Mac mini. Complete login manually in the GUI session.")
        except Exception as exc:
            return LoginResult("failed", f"Could not open login browser: {exc}")

    async def check_login(self) -> LoginStatus:
        playwright = None
        context = None
        try:
            playwright, context = await self._launch_context(self.default_profile_dir, 45000)
            page = context.pages[0] if context.pages else await context.new_page()
            await page.goto("https://x.com/home", wait_until="domcontentloaded", timeout=45000)
            return await detect_login_status(page)
        except Exception as exc:
            return LoginStatus("unknown", f"Login check failed: {exc}")
        finally:
            if context is not None:
                await context.close()
            if playwright is not None:
                await playwright.stop()

    async def fetch_account_timeline(self, plan: FetchPlan) -> FetchResult:
        playwright = None
        context = None
        try:
            playwright, context = await self._launch_context(plan.profile_dir, plan.timeout_seconds * 1000)
            page = context.pages[0] if context.pages else await context.new_page()
            await page.goto(f"https://x.com/{plan.handle}", wait_until="domcontentloaded", timeout=plan.timeout_seconds * 1000)
            text = (await page.locator("body").inner_text(timeout=10000)).lower()
            if "checkpoint" in text:
                return FetchResult(plan.handle, "checkpoint_required", error_code="checkpoint_required")
            if "sign in" in text or "log in" in text or "phone, email, or username" in text:
                return FetchResult(plan.handle, "login_required", error_code="login_required")
            if "this account doesn’t exist" in text or "account doesn’t exist" in text:
                return FetchResult(plan.handle, "not_found", error_code="account_not_found")
            posts = await collect_timeline_posts(page, plan)
            if not posts:
                screenshot = f"./data/screenshots/{plan.handle}_page_structure_changed.png"
                Path(screenshot).parent.mkdir(parents=True, exist_ok=True)
                await page.screenshot(path=screenshot, full_page=True)
                return FetchResult(
                    plan.handle,
                    "page_structure_changed",
                    posts=[],
                    error_code="page_structure_changed",
                    error_message="No timeline posts could be parsed.",
                    screenshot_path=screenshot,
                )
            return FetchResult(plan.handle, "success", posts=posts)
        except Exception as exc:
            return FetchResult(
                plan.handle,
                "failed",
                posts=[],
                error_code="unknown_error",
                error_message=str(exc),
            )
        finally:
            if context is not None:
                await context.close()
            if playwright is not None:
                await playwright.stop()
