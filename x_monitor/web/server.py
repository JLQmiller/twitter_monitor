from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from x_monitor.app.runtime import create_runtime
from x_monitor.app.scheduler import Scheduler
from x_monitor.app.use_cases import (
    CheckLoginUseCase,
    DailyBriefUseCase,
    FetchAccountUseCase,
    OpenLoginBrowserUseCase,
)
from x_monitor.config_layer.defaults import RISK_ACK_TEXT
from x_monitor.config_layer.schemas import AccountInput, SettingsInput
from x_monitor.config_layer.service import ConfigService
from x_monitor.data_layer.db import to_iso, utc_now
from x_monitor.data_layer.repositories import (
    AccountStateRepository,
    EventRepository,
    MaintenanceRepository,
    PostRepository,
    ReportRepository,
    RunRepository,
    SettingRepository,
)
from x_monitor.domain.models import AccountConfig

BASE_DIR = Path(__file__).parent
PROJECT_DIR = BASE_DIR.parent.parent
FRONTEND_DIST_DIR = PROJECT_DIR / "frontend" / "dist"
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

REMOVED_AUTH_SETTING_KEYS = ("admin_password_hash", "session_secret")


def _settings_for_form(settings: dict[str, Any]) -> dict[str, Any]:
    return {key: ("" if value is None else value) for key, value in settings.items()}


def _accepts_html(request: Request) -> bool:
    return "text/html" in request.headers.get("accept", "")


def _frontend_index() -> Path | None:
    index = FRONTEND_DIST_DIR / "index.html"
    return index if index.exists() else None


def _frontend_response() -> FileResponse | None:
    index = _frontend_index()
    return FileResponse(index) if index else None


def _account_payload(account, state: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = account.__dict__.copy()
    payload["state"] = state or {}
    return payload


def _template_context(request: Request, values: dict[str, Any] | None = None) -> dict[str, Any]:
    context: dict[str, Any] = {"request": request}
    context.update(values or {})
    return context


def _cleanup_removed_auth_settings(runtime) -> None:
    with runtime.db.connect() as conn:
        conn.executemany("DELETE FROM settings WHERE key = ?", [(key,) for key in REMOVED_AUTH_SETTING_KEYS])


def create_app(db_path: str | None = None, start_scheduler: bool = True) -> FastAPI:
    runtime = create_runtime(db_path)
    _cleanup_removed_auth_settings(runtime)
    app = FastAPI(title="X Monitor")
    app.state.runtime = runtime
    app.state.scheduler = Scheduler(runtime.db, runtime.browser_executor, runtime.browser_client)
    app.state.scheduler_task = None
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
    if FRONTEND_DIST_DIR.exists():
        app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST_DIR / "assets")), name="frontend_assets")

    @app.on_event("startup")
    async def _startup():
        if start_scheduler:
            app.state.scheduler_task = asyncio.create_task(app.state.scheduler.loop())

    @app.on_event("shutdown")
    async def _shutdown():
        app.state.scheduler.stop()
        task = app.state.scheduler_task
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    @app.get("/")
    async def root():
        frontend = _frontend_response()
        if frontend:
            return frontend
        return RedirectResponse("/dashboard", status_code=303)

    @app.get("/dashboard", response_class=HTMLResponse)
    async def dashboard(request: Request):
        frontend = _frontend_response()
        if frontend:
            return frontend
        config = ConfigService(runtime.db)
        settings = config.get_all_settings()
        run_repo = RunRepository(runtime.db)
        event_repo = EventRepository(runtime.db)
        state_repo = AccountStateRepository(runtime.db)
        return templates.TemplateResponse(
            request,
            "dashboard.html",
            _template_context(
                request,
                {
                    "settings": settings,
                    "browser_busy": runtime.browser_executor.is_busy(),
                    "current_task": runtime.browser_executor.current_task_name,
                    "login_status": SettingRepository(runtime.db).get("last_login_status", "unknown"),
                    "today": run_repo.today_counts(),
                    "events": event_repo.list_recent_events(8),
                    "due_accounts": state_repo.list_due_accounts(utc_now(), 5),
                    "risk_ack_text": RISK_ACK_TEXT,
                },
            ),
        )

    @app.get("/accounts", response_class=HTMLResponse)
    async def accounts_page(request: Request):
        frontend = _frontend_response()
        if frontend:
            return frontend
        config = ConfigService(runtime.db)
        states = {item["handle"]: item for item in AccountStateRepository(runtime.db).list_states()}
        return templates.TemplateResponse(
            request,
            "accounts.html",
            _template_context(request, {"accounts": config.list_accounts(), "states": states}),
        )

    @app.get("/settings", response_class=HTMLResponse)
    async def settings_page(request: Request):
        frontend = _frontend_response()
        if frontend:
            return frontend
        settings = _settings_for_form(ConfigService(runtime.db).get_all_settings())
        return templates.TemplateResponse(
            request,
            "settings.html",
            _template_context(request, {"settings": settings, "risk_ack_text": RISK_ACK_TEXT}),
        )

    @app.get("/posts", response_class=HTMLResponse)
    async def posts_page(request: Request, q: str | None = None, handle: str | None = None):
        frontend = _frontend_response()
        if frontend:
            return frontend
        posts = PostRepository(runtime.db).search_posts(q, handle, 100)
        return templates.TemplateResponse(
            request,
            "posts.html",
            _template_context(request, {"posts": posts, "q": q or "", "handle": handle or ""}),
        )

    @app.get("/posts/export.csv")
    async def posts_export(request: Request, q: str | None = None, handle: str | None = None):
        del request
        path = runtime.db.path.parent / "posts_export.csv"
        PostRepository(runtime.db).export_csv(path, q, handle)
        return PlainTextResponse(path.read_text(encoding="utf-8"), media_type="text/csv")

    @app.get("/reports", response_class=HTMLResponse)
    async def reports_page(request: Request, report_id: str | None = None):
        frontend = _frontend_response()
        if frontend:
            return frontend
        repo = ReportRepository(runtime.db)
        reports = repo.list_reports(limit=50)
        selected = repo.get_report(report_id) if report_id else (reports[0] if reports else None)
        return templates.TemplateResponse(
            request,
            "reports.html",
            _template_context(request, {"reports": reports, "selected": selected}),
        )

    @app.get("/system", response_class=HTMLResponse)
    async def system_page(request: Request):
        frontend = _frontend_response()
        if frontend:
            return frontend
        return templates.TemplateResponse(
            request,
            "system.html",
            _template_context(
                request,
                {
                    "events": EventRepository(runtime.db).list_recent_events(100),
                    "browser_busy": runtime.browser_executor.is_busy(),
                    "current_task": runtime.browser_executor.current_task_name,
                    "db_path": str(runtime.db.path),
                },
            ),
        )

    async def _payload(request: Request) -> dict[str, Any]:
        if "application/json" in request.headers.get("content-type", ""):
            data = await request.json()
            return dict(data)
        form = await request.form()
        return dict(form)

    def _json(data: Any):
        return JSONResponse(data)

    @app.get("/api/status")
    async def api_status():
        config = ConfigService(runtime.db)
        return _json(
            {
                "settings": config.get_all_settings(),
                "browser": {
                    "busy": runtime.browser_executor.is_busy(),
                    "current_task": runtime.browser_executor.current_task_name,
                },
                "login_status": SettingRepository(runtime.db).get("last_login_status", "unknown"),
                "today": RunRepository(runtime.db).today_counts(),
                "events": EventRepository(runtime.db).list_recent_events(8),
                "due_accounts": [
                    account.__dict__
                    for account in AccountStateRepository(runtime.db).list_due_accounts(utc_now(), 5)
                ],
            }
        )

    @app.post("/api/system/pause")
    async def api_pause(request: Request):
        await _payload(request)
        ConfigService(runtime.db).set_setting("global_enabled", False)
        return _json({"ok": True})

    @app.post("/api/system/resume")
    async def api_resume(request: Request):
        await _payload(request)
        config = ConfigService(runtime.db)
        if not config.get_setting("risk_acknowledged", False):
            raise HTTPException(status_code=400, detail="Risk acknowledgement is required")
        config.set_setting("global_enabled", True)
        return _json({"ok": True})

    @app.get("/api/accounts")
    async def api_accounts():
        states = {item["handle"]: item for item in AccountStateRepository(runtime.db).list_states()}
        return _json([
            _account_payload(account, states.get(account.handle))
            for account in ConfigService(runtime.db).list_accounts()
        ])

    @app.post("/api/accounts")
    async def api_create_account(request: Request):
        data = await _payload(request)
        data["enabled"] = str(data.get("enabled", "true")).lower() in {"1", "true", "on", "yes"}
        account_input = AccountInput(**data)
        account = AccountConfig(**account_input.model_dump())
        ConfigService(runtime.db).create_account(account)
        if _accepts_html(request):
            return RedirectResponse("/accounts", status_code=303)
        return _json({"ok": True, "account": account.__dict__})

    @app.put("/api/accounts/{handle}")
    async def api_update_account(request: Request, handle: str):
        data = await _payload(request)
        ConfigService(runtime.db).update_account(handle, data)
        return _json({"ok": True})

    @app.post("/api/accounts/{handle}/pause")
    async def api_pause_account(request: Request, handle: str):
        await _payload(request)
        ConfigService(runtime.db).update_account(handle, {"enabled": False})
        if not _accepts_html(request):
            return _json({"ok": True})
        return RedirectResponse("/accounts", status_code=303)

    @app.post("/api/accounts/{handle}/resume")
    async def api_resume_account(request: Request, handle: str):
        await _payload(request)
        ConfigService(runtime.db).update_account(handle, {"enabled": True})
        if not _accepts_html(request):
            return _json({"ok": True})
        return RedirectResponse("/accounts", status_code=303)

    @app.delete("/api/accounts/{handle}")
    async def api_delete_account(request: Request, handle: str):
        await _payload(request)
        ConfigService(runtime.db).delete_account(handle)
        return _json({"ok": True})

    @app.post("/api/accounts/{handle}/delete")
    async def api_delete_account_form(request: Request, handle: str):
        await _payload(request)
        ConfigService(runtime.db).delete_account(handle)
        return RedirectResponse("/accounts", status_code=303)

    @app.post("/api/accounts/{handle}/fetch-now")
    async def api_fetch_now(request: Request, handle: str):
        await _payload(request)
        result = await FetchAccountUseCase(runtime.db, runtime.browser_executor, runtime.browser_client).run(handle)
        if _accepts_html(request):
            return RedirectResponse("/accounts", status_code=303)
        return _json({"status": result.status, "posts": len(result.posts), "error_message": result.error_message})

    @app.get("/api/settings")
    async def api_settings():
        return _json(ConfigService(runtime.db).get_all_settings())

    @app.put("/api/settings")
    async def api_update_settings(request: Request):
        data = await _payload(request)
        coerced = {
            "global_enabled": str(data.get("global_enabled", "")).lower() in {"1", "true", "on", "yes"},
            "risk_acknowledged": str(data.get("risk_acknowledged", "")).lower() in {"1", "true", "on", "yes"},
            "default_interval_minutes": int(data.get("default_interval_minutes", 60)),
            "jitter_percent": int(data.get("jitter_percent", 20)),
            "failure_cooldown_minutes": int(data.get("failure_cooldown_minutes", 120)),
            "browser_profile_dir": str(data.get("browser_profile_dir", "./data/chrome-profile-x")),
            "browser_timeout_seconds": int(data.get("browser_timeout_seconds", 45)),
            "daily_brief_enabled": str(data.get("daily_brief_enabled", "")).lower() in {"1", "true", "on", "yes"},
            "daily_brief_time": str(data.get("daily_brief_time", "08:30")),
            "analysis_since_hours": int(data.get("analysis_since_hours", 24)),
            "analysis_max_posts": int(data.get("analysis_max_posts", 100)),
            "llm_provider": str(data.get("llm_provider", "none")),
            "llm_model": str(data.get("llm_model", "")),
            "quiet_hours": str(data.get("quiet_hours", "")),
        }
        settings_input = SettingsInput(**coerced)
        ConfigService(runtime.db).update_settings(settings_input.model_dump())
        if _accepts_html(request):
            return RedirectResponse("/settings", status_code=303)
        return _json({"ok": True})

    @app.post("/api/settings")
    async def api_update_settings_form(request: Request):
        return await api_update_settings(request)

    @app.get("/api/posts")
    async def api_posts(q: str | None = None, handle: str | None = None):
        posts = PostRepository(runtime.db).search_posts(q, handle, 100)
        return _json(
            [
                {
                    "id": post.id,
                    "source": post.source,
                    "author_handle": post.author_handle,
                    "post_id": post.post_id,
                    "url": post.url,
                    "text": post.text,
                    "content_hash": post.content_hash,
                    "posted_at": to_iso(post.posted_at),
                    "first_seen_at": to_iso(post.first_seen_at),
                    "last_seen_at": to_iso(post.last_seen_at),
                    "metrics": post.metrics,
                    "raw": post.raw,
                }
                for post in posts
            ]
        )

    @app.get("/api/reports")
    async def api_reports():
        return _json(ReportRepository(runtime.db).list_reports())

    @app.get("/api/reports/{report_id}")
    async def api_report(report_id: str):
        report = ReportRepository(runtime.db).get_report(report_id)
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        return _json(report)

    @app.post("/api/browser/check-login")
    async def api_check_login(request: Request):
        await _payload(request)
        status = await CheckLoginUseCase(runtime.db, runtime.browser_executor, runtime.browser_client).run()
        SettingRepository(runtime.db).set("last_login_status", status.status)
        if _accepts_html(request):
            return RedirectResponse("/system", status_code=303)
        return _json(status.__dict__)

    @app.post("/api/browser/open-login")
    async def api_open_login(request: Request):
        await _payload(request)
        result = await OpenLoginBrowserUseCase(runtime.db, runtime.browser_executor, runtime.browser_client).run()
        if _accepts_html(request):
            return RedirectResponse("/system", status_code=303)
        return _json(result.__dict__)

    @app.post("/api/analysis/daily")
    async def api_analysis_daily(request: Request):
        await _payload(request)
        report = await DailyBriefUseCase(runtime.db).run()
        if _accepts_html(request):
            return RedirectResponse("/reports", status_code=303)
        return _json(report.__dict__)

    @app.post("/api/db/backup")
    async def api_db_backup(request: Request):
        await _payload(request)
        path = MaintenanceRepository(runtime.db).backup_db()
        EventRepository(runtime.db).add_event("info", "maintenance", "Database backup created", {"path": str(path)})
        if _accepts_html(request):
            return RedirectResponse("/system", status_code=303)
        return _json({"ok": True, "path": str(path)})

    @app.get("/api/events")
    async def api_events():
        return _json(EventRepository(runtime.db).list_recent_events())

    @app.get("/{full_path:path}", response_class=HTMLResponse)
    async def frontend_fallback(request: Request, full_path: str):
        del request, full_path
        frontend = _frontend_response()
        if frontend:
            return frontend
        raise HTTPException(status_code=404, detail="Not found")

    return app
