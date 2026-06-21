from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from x_monitor.app.runtime import create_runtime
from x_monitor.app.use_cases import (
    CheckLoginUseCase,
    DailyBriefUseCase,
    FetchAccountUseCase,
    OpenLoginBrowserUseCase,
)
from x_monitor.config_layer.service import ConfigService
from x_monitor.data_layer.db import DEFAULT_DB_PATH, init_db
from x_monitor.data_layer.repositories import MaintenanceRepository


def _print_json(value) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2, default=str))


def cmd_serve(args) -> None:
    import uvicorn
    from x_monitor.web.server import create_app

    app = create_app(db_path=args.db, start_scheduler=not args.no_scheduler)
    uvicorn.run(app, host=args.host, port=args.port, log_level=args.log_level)


def cmd_init_db(args) -> None:
    db = init_db(args.db)
    print(f"Initialized database: {db.path}")


def cmd_config_show(args) -> None:
    runtime = create_runtime(args.db)
    _print_json(ConfigService(runtime.db).get_all_settings())


def cmd_browser_check(args) -> None:
    runtime = create_runtime(args.db)
    status = asyncio.run(CheckLoginUseCase(runtime.db, runtime.browser_executor, runtime.browser_client).run())
    _print_json(status.__dict__)


def cmd_browser_login(args) -> None:
    runtime = create_runtime(args.db)
    result = asyncio.run(OpenLoginBrowserUseCase(runtime.db, runtime.browser_executor, runtime.browser_client).run())
    _print_json(result.__dict__)


def cmd_fetch(args) -> None:
    runtime = create_runtime(args.db)
    result = asyncio.run(FetchAccountUseCase(runtime.db, runtime.browser_executor, runtime.browser_client).run(args.handle))
    _print_json({"status": result.status, "posts": len(result.posts), "error": result.error_message})


def cmd_analyze_daily(args) -> None:
    runtime = create_runtime(args.db)
    report = asyncio.run(DailyBriefUseCase(runtime.db).run())
    print(report.markdown)


def cmd_db_backup(args) -> None:
    runtime = create_runtime(args.db)
    path = MaintenanceRepository(runtime.db).backup_db()
    print(path)


def cmd_doctor(args) -> None:
    runtime = create_runtime(args.db)
    checks = {
        "python": sys.version.split()[0],
        "db_path": str(runtime.db.path),
        "db_exists": runtime.db.path.exists(),
        "data_dir": str(runtime.db.path.parent),
        "playwright_importable": False,
        "web_importable": True,
    }
    try:
        import playwright  # noqa: F401

        checks["playwright_importable"] = True
    except Exception as exc:
        checks["playwright_error"] = str(exc)
    _print_json(checks)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="x-monitor")
    parser.add_argument("--db", default=str(DEFAULT_DB_PATH), help="SQLite database path")
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8787)
    serve.add_argument("--log-level", default="info")
    serve.add_argument("--no-scheduler", action="store_true")
    serve.set_defaults(func=cmd_serve)

    init = sub.add_parser("init-db")
    init.set_defaults(func=cmd_init_db)

    config = sub.add_parser("config")
    config_sub = config.add_subparsers(dest="config_command", required=True)
    config_show = config_sub.add_parser("show")
    config_show.set_defaults(func=cmd_config_show)

    browser = sub.add_parser("browser")
    browser_sub = browser.add_subparsers(dest="browser_command", required=True)
    browser_check = browser_sub.add_parser("check")
    browser_check.set_defaults(func=cmd_browser_check)
    browser_login = browser_sub.add_parser("login")
    browser_login.set_defaults(func=cmd_browser_login)

    fetch = sub.add_parser("fetch")
    fetch.add_argument("handle")
    fetch.set_defaults(func=cmd_fetch)

    analyze = sub.add_parser("analyze")
    analyze_sub = analyze.add_subparsers(dest="analyze_command", required=True)
    analyze_daily = analyze_sub.add_parser("daily")
    analyze_daily.set_defaults(func=cmd_analyze_daily)

    db = sub.add_parser("db")
    db_sub = db.add_subparsers(dest="db_command", required=True)
    backup = db_sub.add_parser("backup")
    backup.set_defaults(func=cmd_db_backup)

    doctor = sub.add_parser("doctor")
    doctor.set_defaults(func=cmd_doctor)
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
