from __future__ import annotations

from x_monitor.domain.models import LoginStatus


async def detect_login_status(page) -> LoginStatus:
    url = page.url.lower()
    body = (await page.locator("body").inner_text(timeout=5000)).lower()
    if "checkpoint" in url or "checkpoint" in body or "verify" in body and "account" in body:
        return LoginStatus("checkpoint_required", "X is showing a checkpoint or verification page.")
    login_markers = ["sign in", "log in", "登录", "phone, email, or username"]
    if "/login" in url or any(marker in body for marker in login_markers):
        return LoginStatus("login_required", "X login is required.")
    ok_markers = ["home", "messages", "profile", "post", "timeline", "主页"]
    if "x.com/home" in url or any(marker in body for marker in ok_markers):
        return LoginStatus("ok", "X session appears to be logged in.")
    return LoginStatus("unknown", "Could not determine X login state.")
