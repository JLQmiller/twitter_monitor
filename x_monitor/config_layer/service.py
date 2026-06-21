from __future__ import annotations

from x_monitor.config_layer.defaults import DEFAULT_SETTINGS
from x_monitor.data_layer.db import Database
from x_monitor.data_layer.repositories import AccountRepository, SettingRepository
from x_monitor.domain.errors import AccountNotFoundError
from x_monitor.domain.models import AccountConfig, AnalysisPlan, FetchPlan


class ConfigService:
    def __init__(self, db: Database):
        self.db = db
        self.settings = SettingRepository(db)
        self.accounts = AccountRepository(db)

    def get_setting(self, key: str, default=None):
        if default is None:
            default = DEFAULT_SETTINGS.get(key)
        return self.settings.get(key, default)

    def set_setting(self, key: str, value):
        self.settings.set(key, value)

    def get_all_settings(self) -> dict:
        values = dict(DEFAULT_SETTINGS)
        stored = self.settings.all()
        for key in DEFAULT_SETTINGS:
            if key in stored:
                values[key] = stored[key]
        return values

    def update_settings(self, patch: dict) -> None:
        values = dict(patch)
        if values.get("global_enabled") and not values.get(
            "risk_acknowledged", self.get_setting("risk_acknowledged", False)
        ):
            values["global_enabled"] = False
        self.settings.set_many(values)

    def list_accounts(self) -> list[AccountConfig]:
        return self.accounts.list_accounts()

    def get_account(self, handle: str) -> AccountConfig:
        account = self.accounts.get_account(handle)
        if account is None:
            raise AccountNotFoundError(f"Account @{handle} is not configured")
        return account

    def create_account(self, account: AccountConfig) -> None:
        self.accounts.create_account(account)

    def update_account(self, handle: str, patch: dict) -> None:
        self.accounts.update_account(handle, patch)

    def delete_account(self, handle: str) -> None:
        self.accounts.delete_account(handle)

    def build_fetch_plan(self, handle: str) -> FetchPlan:
        account = self.get_account(handle)
        return FetchPlan(
            handle=account.handle,
            max_posts=account.max_posts_per_run,
            timeout_seconds=int(self.get_setting("browser_timeout_seconds", 45)),
            profile_dir=str(self.get_setting("browser_profile_dir", "./data/chrome-profile-x")),
            tags=account.tags,
        )

    def build_analysis_plan(self) -> AnalysisPlan:
        return AnalysisPlan(
            enabled=bool(self.get_setting("daily_brief_enabled", True)),
            model=str(self.get_setting("llm_model", "")),
            max_posts=int(self.get_setting("analysis_max_posts", 100)),
            since_hours=int(self.get_setting("analysis_since_hours", 24)),
        )
