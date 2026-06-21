from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class AccountInput(BaseModel):
    handle: str = Field(min_length=1, max_length=64)
    enabled: bool = True
    interval_minutes: int = Field(default=60, ge=5, le=10080)
    max_posts_per_run: int = Field(default=30, ge=1, le=200)
    tags: list[str] = Field(default_factory=list)
    priority: str = "normal"

    @field_validator("handle")
    @classmethod
    def normalize_handle(cls, value: str) -> str:
        return value.strip().lstrip("@").lower()

    @field_validator("tags", mode="before")
    @classmethod
    def normalize_tags(cls, value):
        if value is None:
            return []
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


class SettingsInput(BaseModel):
    global_enabled: bool = False
    risk_acknowledged: bool = False
    default_interval_minutes: int = Field(default=60, ge=5, le=10080)
    jitter_percent: int = Field(default=20, ge=0, le=100)
    failure_cooldown_minutes: int = Field(default=120, ge=1, le=10080)
    browser_profile_dir: str = "./data/chrome-profile-x"
    browser_timeout_seconds: int = Field(default=45, ge=10, le=300)
    daily_brief_enabled: bool = True
    daily_brief_time: str = "08:30"
    analysis_since_hours: int = Field(default=24, ge=1, le=720)
    analysis_max_posts: int = Field(default=100, ge=1, le=1000)
    llm_provider: str = "none"
    llm_model: str = ""
    quiet_hours: str = ""
