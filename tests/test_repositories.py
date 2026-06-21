from datetime import timedelta

from x_monitor.data_layer.db import utc_now
from x_monitor.data_layer.repositories import (
    AccountRepository,
    AccountStateRepository,
    EventRepository,
    PostRepository,
    ReportRepository,
    RunRepository,
)
from x_monitor.domain.models import AccountConfig, AnalysisReport, FetchResult, RawPost


def _post(post_id="1", text="hello $NVDA"):
    return RawPost(
        source="x",
        author_handle="alice",
        post_id=post_id,
        url=f"https://x.com/alice/status/{post_id}" if post_id else None,
        text=text,
        posted_at=utc_now() - timedelta(minutes=5),
        observed_at=utc_now(),
        metrics={"likes": 1},
        raw={},
    )


def test_save_fetch_result_dedupes_by_post_id(db):
    accounts = AccountRepository(db)
    accounts.create_account(AccountConfig("alice", True, 60, 30, [], "normal"))
    runs = RunRepository(db)
    posts = PostRepository(db)
    states = AccountStateRepository(db)
    run_id = runs.start_fetch_run("alice", "manual")

    result = FetchResult("alice", "success", [_post("1"), _post("1")])
    save = posts.save_fetch_result(run_id, result)
    runs.finish_fetch_run(run_id, result, save)
    states.update_after_fetch("alice", result, save)

    assert save.posts_seen == 2
    assert save.posts_new == 1
    assert save.posts_updated == 1
    assert states.get_state("alice")["last_status"] == "success"


def test_save_fetch_result_dedupes_by_hash(db):
    posts = PostRepository(db)
    result = FetchResult("alice", "success", [_post(None, "same text"), _post(None, "same   text")])
    save = posts.save_fetch_result("run", result)
    assert save.posts_new == 1
    assert save.posts_updated == 1


def test_reports_and_events(db):
    report_repo = ReportRepository(db)
    event_repo = EventRepository(db)
    report = AnalysisReport("daily_brief", "Title", "# Title", {"summary": "ok"}, ["1"], None, "test")
    report_id = report_repo.save_report(report)
    event_repo.add_event("info", "test", "hello")

    assert report_repo.get_report(report_id)["title"] == "Title"
    assert event_repo.list_recent_events(1)[0]["message"] == "hello"
