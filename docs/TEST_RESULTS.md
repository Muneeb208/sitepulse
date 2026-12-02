# Verification record — 2 December 2026

These are observed results, not a Phase 1 completion certificate. PostgreSQL 16
integration and partner integration are tracked separately below.

## Environment observed

- Repository initially clean, phase1/backend tracking origin/phase1/backend.
- Authenticated GitHub login: Muneeb208. Existing Git author: Sheikh muneeb,
  sheikhmuneeb208@gmail.com. No identity/global configuration changed.
- A project-only .venv uses Python 3.12.16 from the available bundled runtime.
- Existing PostgreSQL answers server_version_num=170010 and listens only on
  127.0.0.1 / ::1 port 5432. It was not stopped, reconfigured or written to.
- The earlier Homebrew process was no longer running when work resumed; Python
  3.12/PostgreSQL 16 Homebrew binaries were still unavailable. A new installation
  was started with automatic dependent upgrades and cleanup disabled; PostgreSQL
  17 was not stopped or reconfigured. The bundled Python 3.12 venv works now.

## Completed checks

- Python source compilation: passed.
- git diff --check: passed.
- Ignore rules verified for .env/.env.local/.venv/.local/cookies.txt;
  .env.example remains eligible for Git.
- Remote branch fetched; no divergence from the starting commit.
- `python -m pip check`: no broken requirements found after installing all dev deps.

## Automated tests

Command from repository root: `.venv/bin/python -m pytest -q -ra`

Observed after installing all runtime/test dependencies:

```text
66 passed, 3 skipped, 1 warning in 0.17s
```

The 3 skips are explicit PostgreSQL integration tests because TEST_DATABASE_URL
was not set: CRUD/encrypted storage/duplicates, ownership across all object routes,
and saved monitoring history/order/cascading deletes. No SQLite substitute used.
The warning is Starlette's deprecation of its current httpx TestClient adapter;
the tests pass. No warning was hidden. The test-only Fernet adapter does not
count as Mahad's completed production encryption/authentication work.

## Live HTTP and networking checks

- Actual uvicorn on 0.0.0.0:8000, with proxy headers disabled: started successfully.
- `curl -i /api/v1/health`: HTTP 200, consistent JSON, configured hostname/IP,
  database false when targeting the existing wrong-major PostgreSQL 17 server.
- `curl -i /api/v1/websites` without cookie: HTTP 401, `not logged in` envelope.
- Swagger `/docs`: HTTP 200. Actual 200/401 requests appeared in uvicorn logs.
- Temporary verification API was shut down cleanly afterward.
- Direct application-engine connection to the existing PostgreSQL 17 server:
  rejected with `SitePulse requires PostgreSQL 16; connection refused`; no DDL ran.
- A real HTTPS probe of `https://example.com` returned HTTP 200, available true,
  resolved public IPv4/IPv6 addresses, selected IP 104.20.23.154, 36.66ms elapsed,
  null error. This is one observation, not a performance guarantee.
- The Mac's bundled Python lacked a usable default CA configuration. Production
  monitoring explicitly uses certifi roots with certificate and hostname checking
  enabled. TLS verification was never disabled.

## Pending verification

- Real PostgreSQL 16 CRUD, encrypted storage, cascade and monitoring history tests.
- Production Mahad authentication/Fernet/middleware/whoami/socket integration.
- Real two-laptop networking, required port 5432, screenshots and report evidence.

See SETUP_MAC.md for exact local commands and EVIDENCE.md for screenshots.
