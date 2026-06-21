from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


class BrowserExecutor:
    def __init__(self):
        self._lock = asyncio.Lock()
        self.current_task_name: str | None = None

    async def run(self, task_name: str, fn: Callable[[], Awaitable[T]]) -> T:
        async with self._lock:
            self.current_task_name = task_name
            try:
                return await fn()
            finally:
                self.current_task_name = None

    def is_busy(self) -> bool:
        return self._lock.locked()
