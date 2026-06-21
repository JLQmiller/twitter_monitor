# Frontend Testing Plan

This document is the source of truth for testing the React + Vite web console.

## Goals

- Prove that the React console can complete the current dashboard, monitored handle, settings, posts, reports, and system workflows.
- Prove that the frontend talks to the real FastAPI API contract without system login, session, CSRF, or protected routes.
- Keep browser automation deterministic by avoiding real X/Twitter network workflows in frontend E2E.
- Make the default developer and CI checks explicit.

## Test Layers

| Layer | Tooling | Purpose | Command |
|---|---|---|---|
| Type check | TypeScript | Catch API/type drift before runtime | `npm run frontend:typecheck` |
| Unit tests | Vitest | API client, helpers, validation, formatting | `npm run frontend:test:run` |
| Component tests | Vitest + Testing Library | Forms, buttons, loading/error/empty states | `npm run frontend:test:run` |
| Page integration tests | Vitest + mocked API | Page-level query and mutation behavior | `npm run frontend:test:run` |
| E2E smoke | Playwright | Real FastAPI + temporary SQLite + Vite | `npm run frontend:test:e2e` |
| Production build | Vite | Verifies deployable assets for FastAPI static hosting | `npm run frontend:build` |

## Required Test Data

E2E tests must use a disposable SQLite database:

```text
/tmp/x-monitor-e2e.db
```

The E2E backend starts with:

```text
python -m x_monitor --db /tmp/x-monitor-e2e.db serve --host 127.0.0.1 --port 8787 --no-scheduler
```

The E2E suite must not depend on a real X login, real X pages, or the user's real Chrome profile. Fetch/login browser flows should be handled by backend test doubles before they become E2E requirements.

## API Client Cases

- JSON write requests send only the JSON body and standard content headers.
- The client never calls `/api/auth/*`.
- The client never sends `X-CSRF-Token`.
- `/dashboard`, `/accounts`, and `/settings` render directly without redirecting to login.
- `{detail, code}` error payloads become readable UI errors.
- Network failures show retryable errors.
- Empty successful responses do not crash parsing.

## Component And Page Cases

### Dashboard

- Shows global enabled/paused, risk acknowledgement, browser busy/current task, login status, today's run count, and today's new post count.
- Pause calls `/api/system/pause` and refreshes status.
- Resume calls `/api/system/resume`; risk errors are shown.
- Due handles and recent events render empty and non-empty states.

### Monitored Handles

- Lists configured X/Twitter handles with enabled state and fetch state.
- Creates a handle after normalizing `@Alice` to `alice`.
- Edits interval, max posts, tags, and priority.
- Pauses and resumes a handle.
- Deletes only after confirmation.
- Disables row actions while a mutation is pending.
- Fetch Now refreshes accounts, status, and events.
- Fetch Now `login_required` is shown as a warning/status, not a silent success.

### Settings

- Loads all settings into the form.
- Prevents enabling global scheduling unless risk acknowledgement is checked.
- Validates numeric bounds in the browser while keeping backend validation authoritative.
- Saves browser profile, quiet hours, daily brief, and analysis fields.
- Shows success and error states without losing unsaved input.

### Posts

- Synchronizes keyword and handle filters to URL query parameters.
- Restores filters from the URL on reload.
- Shows empty, loading, and error states.
- Renders post URLs as outbound links.
- CSV export preserves current filters.

### Reports

- Lists reports and selects the newest by default.
- Selecting a report renders its Markdown.
- Copy and download operate on the selected report.
- Generate Daily Brief disables the button while running.
- Successful generation refreshes the list and selects the new report.

### System

- Shows browser busy/current task and login status.
- Check Login and Open Login Browser are disabled while the browser executor is busy.
- Check Login refreshes status and events.
- Open Login Browser shows the backend message.
- Backup DB refreshes events and shows the backup path.

## E2E Cases

The current Playwright smoke suite covers:

1. `/dashboard`, `/accounts`, and `/settings` are directly accessible.
2. A monitored handle can be created, paused, resumed, and deleted through the real API.
3. Risk acknowledgement and global enablement can be saved through Settings.
4. Refreshing `/accounts` and `/settings` does not 404.

Future E2E cases should be added when backend test doubles are available:

1. Fetch Now success writes a fake post and makes it visible in Posts.
2. Fetch Now `login_required` disables global scheduling and writes a warning event.
3. Generate Daily Brief creates a new report from seeded posts.
4. System Check Login uses a fake BrowserClient and records an event.
5. Production build fallback opens `/accounts` directly without a 404.

## CI Gate

The frontend refactor is complete only when these pass:

```bash
./dev.sh test
npm install
npm run frontend:typecheck
npm run frontend:test:run
npm run frontend:build
npm run frontend:test:e2e
```

If Playwright browsers are missing, install them with:

```bash
npm --workspace frontend exec playwright install chromium
```
