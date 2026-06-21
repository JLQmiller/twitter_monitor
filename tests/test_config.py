from x_monitor.config_layer.defaults import DEFAULT_SETTINGS
from x_monitor.config_layer.service import ConfigService
from x_monitor.domain.models import AccountConfig


def test_default_settings_initialized(db):
    service = ConfigService(db)
    settings = service.get_all_settings()
    for key, value in DEFAULT_SETTINGS.items():
        assert settings[key] == value


def test_account_crud_and_fetch_plan(db):
    service = ConfigService(db)
    account = AccountConfig("Alice", True, 15, 12, ["ai"], "high")
    service.create_account(account)

    fetched = service.get_account("alice")
    assert fetched.handle == "alice"
    assert fetched.tags == ["ai"]

    service.update_account("alice", {"interval_minutes": 30, "tags": "macro,ai"})
    updated = service.get_account("alice")
    assert updated.interval_minutes == 30
    assert updated.tags == ["macro", "ai"]

    plan = service.build_fetch_plan("alice")
    assert plan.handle == "alice"
    assert plan.max_posts == 12
    assert plan.profile_dir == "./data/chrome-profile-x"

    service.delete_account("alice")
    assert service.list_accounts() == []
