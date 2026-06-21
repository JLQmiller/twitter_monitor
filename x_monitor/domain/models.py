from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Literal


@dataclass
class AccountConfig:
    handle: str
    enabled: bool
    interval_minutes: int
    max_posts_per_run: int
    tags: list[str] = field(default_factory=list)
    priority: str = "normal"


@dataclass
class FetchPlan:
    handle: str
    max_posts: int
    timeout_seconds: int
    profile_dir: str
    tags: list[str] = field(default_factory=list)


@dataclass
class RawPost:
    source: str
    author_handle: str
    post_id: str | None
    url: str | None
    text: str
    posted_at: datetime | None
    observed_at: datetime
    metrics: dict[str, Any] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class FetchResult:
    handle: str
    status: Literal[
        "success",
        "login_required",
        "checkpoint_required",
        "rate_limited",
        "not_found",
        "page_structure_changed",
        "browser_crashed",
        "failed",
    ]
    posts: list[RawPost] = field(default_factory=list)
    error_code: str | None = None
    error_message: str | None = None
    screenshot_path: str | None = None


@dataclass
class SaveResult:
    posts_seen: int
    posts_new: int
    posts_updated: int


@dataclass
class StoredPost:
    id: str
    source: str
    author_handle: str
    post_id: str | None
    url: str | None
    text: str
    content_hash: str
    posted_at: datetime | None
    first_seen_at: datetime
    last_seen_at: datetime
    metrics: dict[str, Any] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class AnalysisPlan:
    enabled: bool
    model: str
    max_posts: int
    since_hours: int


@dataclass
class AnalysisReport:
    report_type: str
    title: str
    markdown: str
    structured: dict[str, Any]
    source_post_ids: list[str]
    model: str | None
    prompt_version: str | None


@dataclass
class LoginStatus:
    status: Literal["ok", "login_required", "checkpoint_required", "unknown"]
    message: str | None = None


@dataclass
class LoginResult:
    status: Literal["opened", "busy", "failed"]
    message: str
