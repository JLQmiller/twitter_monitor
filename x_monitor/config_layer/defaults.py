DEFAULT_SETTINGS = {
    "global_enabled": False,
    "risk_acknowledged": False,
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
}

RISK_ACK_TEXT = (
    "我确认本系统只用于个人本地研究；系统不使用 X 官方 API；该方式可能违反平台条款或触发账号限制；"
    "我不会用于商业化抓取、转售、绕过访问限制或自动互动。"
)
