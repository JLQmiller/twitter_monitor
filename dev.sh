#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ROOT_DIR}"

VENV_DIR="${VENV_DIR:-.venv}"
HOST="${HOST:-${X_MONITOR_HOST:-127.0.0.1}}"
PORT="${PORT:-${X_MONITOR_PORT:-8787}}"
PYTHON_BIN="${PYTHON_BIN:-}"

load_env() {
  if [[ -f ".env" ]]; then
    set -a
    # shellcheck disable=SC1091
    source ".env"
    set +a
    HOST="${HOST:-${X_MONITOR_HOST:-127.0.0.1}}"
    PORT="${PORT:-${X_MONITOR_PORT:-8787}}"
  fi
}

pick_python() {
  if [[ -n "${PYTHON_BIN}" ]]; then
    printf '%s\n' "${PYTHON_BIN}"
    return
  fi
  if command -v python3.12 >/dev/null 2>&1; then
    printf '%s\n' "python3.12"
  elif command -v python3 >/dev/null 2>&1; then
    printf '%s\n' "python3"
  else
    printf '%s\n' "python"
  fi
}

venv_python() {
  printf '%s\n' "${ROOT_DIR}/${VENV_DIR}/bin/python"
}

ensure_venv() {
  if [[ ! -x "$(venv_python)" ]]; then
    local py
    py="$(pick_python)"
    echo "Creating virtualenv with ${py} at ${VENV_DIR}"
    "${py}" -m venv "${VENV_DIR}"
  fi
}

install_deps() {
  ensure_venv
  local py
  py="$(venv_python)"
  echo "Installing editable package and dev dependencies"
  "${py}" -m pip install --upgrade pip
  if "${py}" - <<'PY' >/dev/null 2>&1
import sys
raise SystemExit(0 if sys.version_info >= (3, 12) else 1)
PY
  then
    "${py}" -m pip install -e ".[dev]"
  else
    echo "Python 3.12 is not available; installing dependencies for source-tree debugging with $( "${py}" --version )."
    "${py}" -m pip install \
      "fastapi>=0.115" \
      "uvicorn[standard]>=0.30" \
      "jinja2>=3.1" \
      "python-multipart>=0.0.9" \
      "itsdangerous>=2.2" \
      "playwright>=1.45" \
      "pydantic>=2.8" \
      "pytest>=8.2" \
      "pytest-asyncio>=0.23" \
      "httpx>=0.27"
  fi
}

ensure_runtime() {
  ensure_venv
  local py
  py="$(venv_python)"
  if ! "${py}" - <<'PY' >/dev/null 2>&1
import fastapi
import uvicorn
import jinja2
import pydantic
PY
  then
    install_deps
  fi
}

install_browser() {
  local py
  py="$(venv_python)"
  echo "Installing Playwright Chromium browser"
  "${py}" -m playwright install chromium
}

ensure_node() {
  if ! command -v npm >/dev/null 2>&1; then
    echo "npm is required for the React frontend." >&2
    exit 2
  fi
}

frontend_install() {
  ensure_node
  npm install
}

frontend_dev() {
  ensure_node
  npm run frontend:dev
}

frontend_build() {
  ensure_node
  npm run frontend:build
}

frontend_test() {
  ensure_node
  npm run frontend:typecheck
  npm run frontend:test:run
}

frontend_e2e() {
  ensure_node
  npm run frontend:test:e2e
}

init_db() {
  local py
  py="$(venv_python)"
  "${py}" -m x_monitor init-db
}

serve() {
  local py
  py="$(venv_python)"
  echo "Starting X Monitor at http://${HOST}:${PORT}/dashboard"
  "${py}" -m x_monitor serve --host "${HOST}" --port "${PORT}"
}

serve_no_scheduler() {
  local py
  py="$(venv_python)"
  echo "Starting X Monitor without scheduler at http://${HOST}:${PORT}/dashboard"
  "${py}" -m x_monitor serve --host "${HOST}" --port "${PORT}" --no-scheduler
}

print_help() {
  cat <<'HELP'
X Monitor local dev helper

Usage:
  ./dev.sh setup                  Create .venv and install dependencies
  ./dev.sh browser-install        Install Playwright Chromium browser
  ./dev.sh frontend-install       Install React frontend dependencies
  ./dev.sh frontend-dev           Start Vite frontend dev server
  ./dev.sh frontend-build         Build React frontend for FastAPI hosting
  ./dev.sh frontend-test          Run frontend typecheck and unit tests
  ./dev.sh frontend-e2e           Run Playwright E2E tests
  ./dev.sh init                   Initialize SQLite database
  ./dev.sh serve                  Start local server with scheduler
  ./dev.sh debug                  Setup, init, doctor, then serve without scheduler
  ./dev.sh test                   Run pytest
  ./dev.sh doctor                 Run x_monitor doctor
  ./dev.sh config                 Show public settings
  ./dev.sh check-login            Check X login state with Playwright
  ./dev.sh login-browser          Open local Chrome login browser
  ./dev.sh fetch <handle>         Fetch one configured account now
  ./dev.sh daily                  Generate daily report
  ./dev.sh backup                 Backup SQLite DB
  ./dev.sh clean                  Remove Python/test caches

Useful env vars:
  HOST=127.0.0.1 PORT=8787 ./dev.sh serve
  PYTHON_BIN=python3.12 ./dev.sh setup
HELP
}

main() {
  load_env
  local cmd="${1:-help}"
  shift || true

  case "${cmd}" in
    setup)
      install_deps
      ;;
    browser-install)
      ensure_venv
      install_browser
      ;;
    frontend-install)
      frontend_install
      ;;
    frontend-dev)
      frontend_dev
      ;;
    frontend-build)
      frontend_build
      ;;
    frontend-test)
      frontend_test
      ;;
    frontend-e2e)
      frontend_e2e
      ;;
    init)
      ensure_runtime
      init_db
      ;;
    serve)
      ensure_runtime
      init_db
      serve
      ;;
    debug)
      ensure_runtime
      init_db
      "$(venv_python)" -m x_monitor doctor
      serve_no_scheduler
      ;;
    test)
      ensure_runtime
      "$(venv_python)" -m pytest "$@"
      ;;
    doctor)
      ensure_runtime
      "$(venv_python)" -m x_monitor doctor
      ;;
    config)
      ensure_runtime
      "$(venv_python)" -m x_monitor config show
      ;;
    check-login)
      ensure_runtime
      "$(venv_python)" -m x_monitor browser check
      ;;
    login-browser)
      ensure_runtime
      "$(venv_python)" -m x_monitor browser login
      ;;
    fetch)
      ensure_runtime
      if [[ $# -ne 1 ]]; then
        echo "Usage: ./dev.sh fetch <handle>" >&2
        exit 2
      fi
      "$(venv_python)" -m x_monitor fetch "$1"
      ;;
    daily)
      ensure_runtime
      "$(venv_python)" -m x_monitor analyze daily
      ;;
    backup)
      ensure_runtime
      "$(venv_python)" -m x_monitor db backup
      ;;
    clean)
      find x_monitor tests -type d -name __pycache__ -prune -exec rm -rf {} +
      rm -rf .pytest_cache
      rm -rf frontend/test-results frontend/playwright-report
      echo "Cleaned Python/test caches"
      ;;
    help|-h|--help)
      print_help
      ;;
    *)
      echo "Unknown command: ${cmd}" >&2
      print_help >&2
      exit 2
      ;;
  esac
}

main "$@"
