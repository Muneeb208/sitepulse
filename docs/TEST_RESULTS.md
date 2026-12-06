# Verification record — 2 December 2026

Latest local execution: [7 December evidence run](LOCAL_EVIDENCE_2026-12-07.md).
79 automated tests and 42 checked live curl requests passed. Local screenshots
and sanitized transcripts have been delivered; remote-device/5432 items remain.

These are observed results, not a Phase 1 completion certificate. The initial
2 December baseline below passed; the merged 6 December integration results are
recorded at the end. Real remote-device screenshots remain pending.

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

## Pending verification after initial 2 December baseline

- Production Mahad authentication/Fernet/middleware/whoami/socket integration.
- Real two-laptop networking, final PG16 port 5432 arrangement, screenshots and report evidence.

See verification-output.txt for the captured initial PG16 test run, live health
JSON and actual TCP output; these are text results, not fabricated screenshots.
See SETUP_MAC.md for exact local commands and EVIDENCE.md for required screenshots.

## Integration review and merge — 6 December 2026

- Reviewed Mahad's head 1acdecd, all 20 added files, against the shared baseline.
  No merge-blocking findings in the assigned scope; whitespace checks passed.
- Independent pre-merge test run: 79 passed, no skips, 1 existing test-library
  deprecation warning in 5.56 seconds, against PostgreSQL 16.16.
- PR #1 approved under Muneeb208, changed from draft to ready, and merged into
  phase1/backend as d26186152246ae963e8ca2e9cb47bfa0e22cdd42. Mahad80's three
  commits and authorship were preserved. main was not changed.
- The merged local working branch passed 79 tests with no skips and 1 warning
  in 5.90 seconds using backend.tests.run_postgres. pip check reported no broken
  requirements. Production auth/Fernet adapter integration is now covered.
- Real socket test 1: localhost listener and localhost client reported LOCAL,
  client IP 127.0.0.1, and an established TCP connection.
- Real socket test 3: wildcard listener and same-Mac LAN client reported LOCAL,
  client/server IP 192.168.1.18, and an established TCP connection.
- A supplemental same-Mac attempt at the LAN address while bound only to
  127.0.0.1 was refused. This was not labelled as partner-laptop test 2.
- Transcript: LOCAL_SOCKET_CHECKS_2026-12-06.txt. No remote results or screenshots
  were fabricated. Both owned temporary socket listeners were stopped.
- Missing/blank local JWT/Fernet settings were configured in ignored .env,
  with private keys not displayed. Existing non-empty keys were preserved.
  SERVER_IP was set to the current local LAN address for the demonstration.
- The merged integrated app was started on port 8000: actual health returned
  200 with database true, local whoami returned 200/local, auth/me without a
  cookie returned 401, and Swagger returned 200. No demo accounts were created
  by these public-route checks; user-driven screenshots remain to be captured.

Remaining: real second-device tests 2/4, remote whoami, external DB refusal,
final PostgreSQL 16/5432 evidence, manual screenshots and report. The brief
specifies the same Wi-Fi/hotspot. Any VPN/VM/phone substitute needs TA approval
and an accurate method label. See FINAL_PHASE1_TEST_GUIDE.md for the sequence.
The user currently has only the Mac available; no second-device or VM test has
been claimed. Disk space is low. Only our temporary package installers and the
cached Python/PG16/ICU installers fetched for this project were cleared; installed
software and database data were retained.
