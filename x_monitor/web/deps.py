from __future__ import annotations

from fastapi import Request

from x_monitor.app.runtime import RuntimeContext


def get_runtime(request: Request) -> RuntimeContext:
    return request.app.state.runtime
