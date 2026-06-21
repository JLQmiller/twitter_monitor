from enum import StrEnum


class FetchStatus(StrEnum):
    SUCCESS = "success"
    LOGIN_REQUIRED = "login_required"
    CHECKPOINT_REQUIRED = "checkpoint_required"
    RATE_LIMITED = "rate_limited"
    NOT_FOUND = "not_found"
    PAGE_STRUCTURE_CHANGED = "page_structure_changed"
    BROWSER_CRASHED = "browser_crashed"
    FAILED = "failed"


class Priority(StrEnum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
