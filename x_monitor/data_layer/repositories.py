from __future__ import annotations

import shutil
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from x_monitor.data_layer.db import (
    Database,
    from_iso,
    json_dumps,
    json_loads,
    to_iso,
    utc_now,
)
from x_monitor.data_layer.dedupe import content_hash
from x_monitor.domain.models import (
    AccountConfig,
    AnalysisReport,
    FetchResult,
    RawPost,
    SaveResult,
    StoredPost,
)


def _handle(value: str) -> str:
    return value.strip().lstrip("@").lower()


def _account_from_row(row) -> AccountConfig:
    return AccountConfig(
        handle=row["handle"],
        enabled=bool(row["enabled"]),
        interval_minutes=int(row["interval_minutes"]),
        max_posts_per_run=int(row["max_posts_per_run"]),
        tags=json_loads(row["tags_json"], []),
        priority=row["priority"],
    )


def _post_from_row(row) -> StoredPost:
    return StoredPost(
        id=row["id"],
        source=row["source"],
        author_handle=row["author_handle"],
        post_id=row["post_id"],
        url=row["url"],
        text=row["text"],
        content_hash=row["content_hash"],
        posted_at=from_iso(row["posted_at"]),
        first_seen_at=from_iso(row["first_seen_at"]) or utc_now(),
        last_seen_at=from_iso(row["last_seen_at"]) or utc_now(),
        metrics=json_loads(row["metrics_json"], {}),
        raw=json_loads(row["raw_json"], {}),
    )


class SettingRepository:
    def __init__(self, db: Database):
        self.db = db

    def get(self, key: str, default: Any = None) -> Any:
        with self.db.connect() as conn:
            row = conn.execute("SELECT value_json FROM settings WHERE key = ?", (key,)).fetchone()
        if row is None:
            return default
        return json_loads(row["value_json"], default)

    def set(self, key: str, value: Any) -> None:
        now = to_iso(utc_now())
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO settings(key, value_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                  value_json = excluded.value_json,
                  updated_at = excluded.updated_at
                """,
                (key, json_dumps(value), now),
            )

    def all(self) -> dict[str, Any]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT key, value_json FROM settings ORDER BY key").fetchall()
        return {row["key"]: json_loads(row["value_json"]) for row in rows}

    def set_many(self, values: dict[str, Any]) -> None:
        now = to_iso(utc_now())
        with self.db.connect() as conn:
            for key, value in values.items():
                conn.execute(
                    """
                    INSERT INTO settings(key, value_json, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET
                      value_json = excluded.value_json,
                      updated_at = excluded.updated_at
                    """,
                    (key, json_dumps(value), now),
                )


class AccountRepository:
    def __init__(self, db: Database):
        self.db = db

    def list_accounts(self) -> list[AccountConfig]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM accounts ORDER BY handle").fetchall()
        return [_account_from_row(row) for row in rows]

    def get_account(self, handle: str) -> AccountConfig | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM accounts WHERE handle = ?", (_handle(handle),)).fetchone()
        return _account_from_row(row) if row else None

    def create_account(self, account: AccountConfig) -> None:
        now = to_iso(utc_now())
        handle = _handle(account.handle)
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO accounts(
                  handle, enabled, interval_minutes, max_posts_per_run,
                  tags_json, priority, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    handle,
                    int(account.enabled),
                    account.interval_minutes,
                    account.max_posts_per_run,
                    json_dumps(account.tags),
                    account.priority,
                    now,
                    now,
                ),
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO accounts_state(handle, next_fetch_at, updated_at)
                VALUES (?, ?, ?)
                """,
                (handle, now, now),
            )

    def update_account(self, handle: str, patch: dict[str, Any]) -> None:
        allowed = {"enabled", "interval_minutes", "max_posts_per_run", "tags", "priority"}
        pairs: list[tuple[str, Any]] = []
        for key, value in patch.items():
            if key not in allowed:
                continue
            if key == "tags":
                if isinstance(value, str):
                    tags = [item.strip() for item in value.split(",") if item.strip()]
                else:
                    tags = value or []
                pairs.append(("tags_json", json_dumps(tags)))
            elif key == "enabled":
                pairs.append(("enabled", int(bool(value))))
            else:
                pairs.append((key, value))
        if not pairs:
            return
        pairs.append(("updated_at", to_iso(utc_now())))
        set_sql = ", ".join(f"{column} = ?" for column, _ in pairs)
        values = [value for _, value in pairs]
        values.append(_handle(handle))
        with self.db.connect() as conn:
            conn.execute(f"UPDATE accounts SET {set_sql} WHERE handle = ?", values)

    def delete_account(self, handle: str) -> None:
        normalized = _handle(handle)
        with self.db.connect() as conn:
            conn.execute("DELETE FROM accounts WHERE handle = ?", (normalized,))
            conn.execute("DELETE FROM accounts_state WHERE handle = ?", (normalized,))


class AccountStateRepository:
    def __init__(self, db: Database):
        self.db = db

    def get_state(self, handle: str) -> dict[str, Any] | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM accounts_state WHERE handle = ?", (_handle(handle),)).fetchone()
        return dict(row) if row else None

    def update_after_fetch(self, handle: str, result: FetchResult, save: SaveResult) -> None:
        del save
        normalized = _handle(handle)
        now = utc_now()
        now_s = to_iso(now)
        success = result.status == "success"
        with self.db.connect() as conn:
            account = conn.execute(
                "SELECT interval_minutes FROM accounts WHERE handle = ?",
                (normalized,),
            ).fetchone()
            settings = {
                row["key"]: json_loads(row["value_json"])
                for row in conn.execute(
                    "SELECT key, value_json FROM settings WHERE key IN (?, ?)",
                    ("failure_cooldown_minutes", "global_enabled"),
                ).fetchall()
            }
            state = conn.execute(
                "SELECT consecutive_failures FROM accounts_state WHERE handle = ?",
                (normalized,),
            ).fetchone()
            interval = int(account["interval_minutes"]) if account else 60
            cooldown = int(settings.get("failure_cooldown_minutes", 120))
            failures = 0 if success else int(state["consecutive_failures"] if state else 0) + 1
            next_fetch = now + timedelta(minutes=interval if success else cooldown)
            cooldown_until = None if success else to_iso(next_fetch)
            last_success_at = now_s if success else None
            conn.execute(
                """
                INSERT INTO accounts_state(
                  handle, last_fetch_at, last_success_at, next_fetch_at,
                  last_status, consecutive_failures, cooldown_until, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(handle) DO UPDATE SET
                  last_fetch_at = excluded.last_fetch_at,
                  last_success_at = COALESCE(excluded.last_success_at, accounts_state.last_success_at),
                  next_fetch_at = excluded.next_fetch_at,
                  last_status = excluded.last_status,
                  consecutive_failures = excluded.consecutive_failures,
                  cooldown_until = excluded.cooldown_until,
                  updated_at = excluded.updated_at
                """,
                (
                    normalized,
                    now_s,
                    last_success_at,
                    to_iso(next_fetch),
                    result.status,
                    failures,
                    cooldown_until,
                    now_s,
                ),
            )
            if result.status in {"login_required", "checkpoint_required"}:
                conn.execute(
                    """
                    INSERT INTO settings(key, value_json, updated_at)
                    VALUES ('global_enabled', 'false', ?)
                    ON CONFLICT(key) DO UPDATE SET value_json = 'false', updated_at = excluded.updated_at
                    """,
                    (now_s,),
                )

    def list_due_accounts(self, now: datetime, limit: int = 1) -> list[AccountConfig]:
        now_s = to_iso(now)
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT a.* FROM accounts a
                LEFT JOIN accounts_state s ON s.handle = a.handle
                WHERE a.enabled = 1
                  AND (s.cooldown_until IS NULL OR s.cooldown_until <= ?)
                  AND (s.next_fetch_at IS NULL OR s.next_fetch_at <= ?)
                ORDER BY COALESCE(s.next_fetch_at, a.created_at) ASC
                LIMIT ?
                """,
                (now_s, now_s, limit),
            ).fetchall()
        return [_account_from_row(row) for row in rows]

    def list_states(self) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM accounts_state ORDER BY handle").fetchall()
        return [dict(row) for row in rows]


class RunRepository:
    def __init__(self, db: Database):
        self.db = db

    def start_fetch_run(self, handle: str, trigger_type: str) -> str:
        run_id = str(uuid.uuid4())
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO fetch_runs(id, handle, trigger_type, started_at, status)
                VALUES (?, ?, ?, ?, 'running')
                """,
                (run_id, _handle(handle), trigger_type, to_iso(utc_now())),
            )
        return run_id

    def finish_fetch_run(self, run_id: str, result: FetchResult, save: SaveResult) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                UPDATE fetch_runs SET
                  ended_at = ?,
                  status = ?,
                  posts_seen = ?,
                  posts_new = ?,
                  error_code = ?,
                  error_message = ?,
                  screenshot_path = ?
                WHERE id = ?
                """,
                (
                    to_iso(utc_now()),
                    result.status,
                    save.posts_seen,
                    save.posts_new,
                    result.error_code,
                    result.error_message,
                    result.screenshot_path,
                    run_id,
                ),
            )

    def list_recent_fetch_runs(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM fetch_runs ORDER BY started_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def today_counts(self) -> dict[str, int]:
        today = utc_now().date().isoformat()
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) AS runs, COALESCE(SUM(posts_new), 0) AS posts_new
                FROM fetch_runs
                WHERE substr(started_at, 1, 10) = ?
                """,
                (today,),
            ).fetchone()
        return {"runs": int(row["runs"]), "posts_new": int(row["posts_new"])}


class PostRepository:
    def __init__(self, db: Database):
        self.db = db

    def _save_post(self, conn, post: RawPost) -> tuple[bool, bool]:
        posted_at_s = to_iso(post.posted_at)
        observed_at_s = to_iso(post.observed_at)
        c_hash = content_hash(post.author_handle, post.text, posted_at_s)
        row = None
        if post.post_id:
            row = conn.execute(
                "SELECT id FROM posts WHERE author_handle = ? AND post_id = ?",
                (_handle(post.author_handle), post.post_id),
            ).fetchone()
        if row is None:
            row = conn.execute(
                "SELECT id FROM posts WHERE author_handle = ? AND content_hash = ?",
                (_handle(post.author_handle), c_hash),
            ).fetchone()
        if row:
            conn.execute(
                """
                UPDATE posts SET
                  last_seen_at = ?,
                  metrics_json = ?,
                  raw_json = ?
                WHERE id = ?
                """,
                (observed_at_s, json_dumps(post.metrics), json_dumps(post.raw), row["id"]),
            )
            return False, True
        conn.execute(
            """
            INSERT INTO posts(
              id, source, author_handle, post_id, url, text, content_hash,
              posted_at, first_seen_at, last_seen_at, metrics_json, raw_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                post.source,
                _handle(post.author_handle),
                post.post_id,
                post.url,
                post.text,
                c_hash,
                posted_at_s,
                observed_at_s,
                observed_at_s,
                json_dumps(post.metrics),
                json_dumps(post.raw),
            ),
        )
        return True, False

    def save_fetch_result(self, run_id: str, result: FetchResult) -> SaveResult:
        del run_id
        new = 0
        updated = 0
        if result.status != "success":
            return SaveResult(posts_seen=len(result.posts), posts_new=0, posts_updated=0)
        with self.db.connect() as conn:
            for post in result.posts:
                was_new, was_updated = self._save_post(conn, post)
                new += int(was_new)
                updated += int(was_updated)
        return SaveResult(posts_seen=len(result.posts), posts_new=new, posts_updated=updated)

    def list_recent_posts(self, since: datetime, limit: int = 100) -> list[StoredPost]:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM posts
                WHERE last_seen_at >= ?
                ORDER BY last_seen_at DESC
                LIMIT ?
                """,
                (to_iso(since), limit),
            ).fetchall()
        return [_post_from_row(row) for row in rows]

    def search_posts(self, query: str | None, handle: str | None, limit: int = 100) -> list[StoredPost]:
        where = []
        values: list[Any] = []
        if query:
            where.append("text LIKE ?")
            values.append(f"%{query}%")
        if handle:
            where.append("author_handle = ?")
            values.append(_handle(handle))
        sql = "SELECT * FROM posts"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY last_seen_at DESC LIMIT ?"
        values.append(limit)
        with self.db.connect() as conn:
            rows = conn.execute(sql, values).fetchall()
        return [_post_from_row(row) for row in rows]

    def export_csv(self, destination: str | Path, query: str | None = None, handle: str | None = None) -> Path:
        import csv

        path = Path(destination)
        posts = self.search_posts(query=query, handle=handle, limit=10000)
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(["id", "author_handle", "post_id", "url", "text", "posted_at", "first_seen_at"])
            for post in posts:
                writer.writerow(
                    [
                        post.id,
                        post.author_handle,
                        post.post_id or "",
                        post.url or "",
                        post.text,
                        to_iso(post.posted_at) or "",
                        to_iso(post.first_seen_at) or "",
                    ]
                )
        return path


class ReportRepository:
    def __init__(self, db: Database):
        self.db = db

    def start_analysis_run(self, report_type: str, model: str | None, input_post_count: int) -> str:
        run_id = str(uuid.uuid4())
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO analysis_runs(id, report_type, started_at, status, model, input_post_count)
                VALUES (?, ?, ?, 'running', ?, ?)
                """,
                (run_id, report_type, to_iso(utc_now()), model, input_post_count),
            )
        return run_id

    def finish_analysis_run(self, run_id: str, status: str, error_message: str | None = None) -> None:
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE analysis_runs SET ended_at = ?, status = ?, error_message = ? WHERE id = ?",
                (to_iso(utc_now()), status, error_message, run_id),
            )

    def save_report(self, report: AnalysisReport, analysis_run_id: str | None = None) -> str:
        report_id = str(uuid.uuid4())
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO reports(
                  id, analysis_run_id, report_type, title, markdown, json,
                  source_post_ids_json, model, prompt_version, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report_id,
                    analysis_run_id,
                    report.report_type,
                    report.title,
                    report.markdown,
                    json_dumps(report.structured),
                    json_dumps(report.source_post_ids),
                    report.model,
                    report.prompt_version,
                    to_iso(utc_now()),
                ),
            )
        return report_id

    def list_reports(self, report_type: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        sql = "SELECT * FROM reports"
        values: list[Any] = []
        if report_type:
            sql += " WHERE report_type = ?"
            values.append(report_type)
        sql += " ORDER BY created_at DESC LIMIT ?"
        values.append(limit)
        with self.db.connect() as conn:
            rows = conn.execute(sql, values).fetchall()
        return [dict(row) for row in rows]

    def get_report(self, report_id: str) -> dict[str, Any] | None:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
        return dict(row) if row else None


class EventRepository:
    def __init__(self, db: Database):
        self.db = db

    def add_event(
        self,
        level: str,
        source: str,
        message: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO events(id, level, source, message, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), level, source, message, json_dumps(payload or {}), to_iso(utc_now())),
            )

    def list_recent_events(self, limit: int = 100) -> list[dict[str, Any]]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM events ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]


class MaintenanceRepository:
    def __init__(self, db: Database):
        self.db = db

    def backup_db(self) -> Path:
        self.db.ensure_dirs()
        destination = self.db.path.parent / "backups" / f"x_monitor_{utc_now().strftime('%Y%m%d_%H%M%S')}.db"
        if self.db.path.exists():
            shutil.copy2(self.db.path, destination)
        else:
            destination.touch()
        return destination
