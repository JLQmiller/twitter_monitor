from datetime import timedelta

import pytest

from x_monitor.browser_layer.browser_executor import BrowserExecutor
from x_monitor.config_layer.service import ConfigService
from x_monitor.data_layer.db import utc_now
from x_monitor.domain.models import AccountConfig, FetchResult, RawPost
from x_monitor.app.use_cases import FetchAccountUseCase


class FakeBrowserClient:
    def __init__(self, result=None, exc=None):
        self.result = result
        self.exc = exc

    async def fetch_account_timeline(self, plan):
        if self.exc:
            raise self.exc
        return self.result


def _success_result():
    return FetchResult(
        "alice",
        "success",
        [
            RawPost(
                source="x",
                author_handle="alice",
                post_id="1",
                url="https://x.com/alice/status/1",
                text="hello",
                posted_at=utc_now() - timedelta(minutes=1),
                observed_at=utc_now(),
                metrics={},
                raw={},
            )
        ],
    )


@pytest.mark.asyncio
async def test_fetch_success(db):
    ConfigService(db).create_account(AccountConfig("alice", True, 60, 30, [], "normal"))
    use_case = FetchAccountUseCase(db, BrowserExecutor(), FakeBrowserClient(_success_result()))
    result = await use_case.run("alice")
    assert result.status == "success"


@pytest.mark.asyncio
async def test_fetch_login_required(db):
    ConfigService(db).create_account(AccountConfig("alice", True, 60, 30, [], "normal"))
    use_case = FetchAccountUseCase(db, BrowserExecutor(), FakeBrowserClient(FetchResult("alice", "login_required")))
    result = await use_case.run("alice")
    assert result.status == "login_required"
    assert ConfigService(db).get_setting("global_enabled") is False


@pytest.mark.asyncio
async def test_fetch_exception(db):
    ConfigService(db).create_account(AccountConfig("alice", True, 60, 30, [], "normal"))
    use_case = FetchAccountUseCase(db, BrowserExecutor(), FakeBrowserClient(exc=RuntimeError("boom")))
    result = await use_case.run("alice")
    assert result.status == "failed"
    assert result.error_code == "unknown_error"
