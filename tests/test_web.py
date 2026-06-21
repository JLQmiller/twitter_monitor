from fastapi.testclient import TestClient

from x_monitor.data_layer.repositories import SettingRepository
from x_monitor.web.server import create_app


def _client(db):
    app = create_app(str(db.path), start_scheduler=False)
    return TestClient(app)


def test_api_and_spa_routes_are_open(db):
    client = _client(db)
    response = client.get("/api/status")
    assert response.status_code == 200
    assert client.get("/api/accounts").status_code == 200
    page = client.get("/dashboard")
    assert page.status_code == 200


def test_create_app_cleans_removed_auth_settings(db):
    settings = SettingRepository(db)
    settings.set("admin_password_hash", "legacy")
    settings.set("session_secret", "legacy")
    client = _client(db)

    assert client.get("/api/status").status_code == 200
    assert settings.get("admin_password_hash") is None
    assert settings.get("session_secret") is None


def test_accounts_crud_api(db):
    client = _client(db)
    response = client.post(
        "/api/accounts",
        json={"handle": "alice", "interval_minutes": 60, "max_posts_per_run": 30},
    )
    assert response.status_code == 200
    assert client.get("/api/accounts").json()[0]["handle"] == "alice"


def test_settings_update(db):
    client = _client(db)
    response = client.post(
        "/api/settings",
        json={
            "risk_acknowledged": True,
            "global_enabled": True,
            "default_interval_minutes": 60,
            "jitter_percent": 20,
            "failure_cooldown_minutes": 120,
            "browser_profile_dir": "./data/chrome-profile-x",
            "browser_timeout_seconds": 45,
            "daily_brief_enabled": True,
            "daily_brief_time": "08:30",
            "analysis_since_hours": 24,
            "analysis_max_posts": 100,
            "llm_provider": "none",
            "llm_model": "",
            "quiet_hours": "",
        },
    )
    assert response.status_code == 200
    settings = client.get("/api/settings").json()
    assert settings["risk_acknowledged"] is True
    assert settings["global_enabled"] is True


def test_system_pause_without_csrf(db):
    client = _client(db)
    assert client.post("/api/system/pause", json={}).status_code == 200
    assert client.get("/api/settings").json()["global_enabled"] is False
