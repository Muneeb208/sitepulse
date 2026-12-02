# Verification record — 2 December 2026

These are observed results, not a Phase 1 completion certificate. Muneeb's database
integration passed; Mahad's production integration and two-laptop evidence remain.

## Environment observed

- Repository initially clean, phase1/backend tracking origin/phase1/backend.
- Authenticated GitHub login: Muneeb208. Existing Git author: Sheikh muneeb,
  sheikhmuneeb208@gmail.com. No identity/global configuration changed.
- A project-only .venv uses Python 3.12.16 from the available bundled runtime.
- Existing PostgreSQL answers server_version_num=170010 and listens only on
  127.0.0.1 / ::1 port 5432. It was not stopped, reconfigured or written to.
- Homebrew installation completed: Python 3.12.16 and PostgreSQL 16.16. Cleanup
  and automatic upgrades of installed dependents were disabled for this attempt.
  PostgreSQL 16 is keg-only; PostgreSQL 17 remains linked and running on 5432.
- Dedicated password-protected SitePulse cluster is `.local/pg16`, listening on
  127.0.0.1:55416. New application/test databases use a non-superuser database role.
  Local .env and .local credential files are private and ignored; secrets were
  neither displayed nor committed. No application users/admins were seeded.

## Completed checks

- Python source compilation: passed.
- git diff --check: passed.
- Ignore rules verified for .env/.env.local/.venv/.local/cookies.txt;
  .env.example remains eligible for Git.
- Remote branch fetched; no divergence from the starting commit.
- `python -m pip check`: no broken requirements found after installing all dev deps.

## Automated tests

Final repeatable command from repository root:
`.venv/bin/python -m backend.tests.run_postgres`

Observed after installing all runtime/test dependencies:

```text
69 passed, 1 warning in 0.43s
```

All 69 tests passed with no skips, including real PostgreSQL 16 CRUD/encrypted
storage/duplicates, ownership across all object routes (including admin users),
and saved monitoring history/order/cascading deletes. Tests used isolated schemas
in sitepulse_test and dropped only those schemas afterward. No SQLite substitute.
The earlier default run without TEST_DATABASE_URL had 66 passes and 3 skips;
those database tests were subsequently run successfully, not counted as passes
before execution. The test runner derives the test URL privately from local .env.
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
- Actual PG16 health on port 55416 returned true, then false after stopping only
  `.local/pg16`, then true after restarting it. Actual backend/DB TCP connections
  showed both endpoints on 127.0.0.1. PG16 was left running; temporary API stopped.
- PostgreSQL 17 was queried again after installation and database tests; it still
  reported server_version_num=170010 on 5432. Its service/data were not changed.
- Direct application-engine connection to the existing PostgreSQL 17 server:
  rejected with `SitePulse requires PostgreSQL 16; connection refused`; no DDL ran.
- A real HTTPS probe of `https://example.com` returned HTTP 200, available true,
  resolved public IPv4/IPv6 addresses, selected IP 104.20.23.154, 36.66ms elapsed,
  null error. This is one observation, not a performance guarantee.
- The Mac's bundled Python lacked a usable default CA configuration. Production
  monitoring explicitly uses certifi roots with certificate and hostname checking
  enabled. TLS verification was never disabled.

## Pending verification

- Production Mahad authentication/Fernet/middleware/whoami/socket integration.
- Real two-laptop networking, final PG16 port 5432 arrangement, screenshots and report evidence.

See verification-output.txt for the captured initial PG16 test run, live health
JSON and actual TCP output; these are text results, not fabricated screenshots.
See SETUP_MAC.md for exact local commands and EVIDENCE.md for required screenshots.
