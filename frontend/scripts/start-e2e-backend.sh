#!/usr/bin/env sh
set -eu

DB_PATH="${X_MONITOR_E2E_DB_PATH:-/tmp/x-monitor-e2e.db}"
rm -f "${DB_PATH}" "${DB_PATH}-shm" "${DB_PATH}-wal"

cd ..
./.venv/bin/python -m x_monitor --db "${DB_PATH}" serve --host 127.0.0.1 --port 8787 --no-scheduler
