from __future__ import annotations

from dataclasses import dataclass

from x_monitor.browser_layer.browser_client import BrowserClient
from x_monitor.browser_layer.browser_executor import BrowserExecutor
from x_monitor.data_layer.db import Database


@dataclass
class RuntimeContext:
    db: Database
    browser_executor: BrowserExecutor
    browser_client: BrowserClient


def create_runtime(db_path: str | None = None) -> RuntimeContext:
    db = Database(db_path)
    db.init()
    return RuntimeContext(db=db, browser_executor=BrowserExecutor(), browser_client=BrowserClient())
