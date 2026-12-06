# Honest Phase 1 evidence checklist

For the integrated app after PR #1, follow FINAL_PHASE1_TEST_GUIDE.md in order.
The combined suite passes 79 tests. Real local socket cases 1/3 have been checked;
the remaining screenshots and remote-device checks still need to be captured.

Capture real output only. Mark pending until performed. Do not expose passwords,
JWTs, cookies, Fernet keys or .env. Store local evidence under ignored evidence/.
This document provides commands, not claims that the following tests passed.
On macOS, use Command+Shift+4 to capture the relevant Terminal/browser area after
running each test; include the command, actual result and machine label. Redact
credentials before sharing. Do not crop away errors/skips to imply a pass.

Already verified locally: 69 automated tests including real PostgreSQL 16; live
health true/false/true; actual backend-to-database loopback TCP on port 55416.
See TEST_RESULTS.md and verification-output.txt. The two-laptop and partner-module
items below remain submission evidence to gather; text logs are not screenshots.

## Muneeb: current foundation checks

With the backend running on 8000 in another Terminal tab:

```bash
cd ~/sitepulse
curl -i http://127.0.0.1:8000/api/v1/health
curl -i http://127.0.0.1:8000/api/v1/websites
.venv/bin/python -m backend.tests.run_postgres
```

Capture: Python 3.12 version; PG16 binary/server version; pytest summary with
skips visible; health database true and false using only the dedicated PG16
instance; missing-cookie 401. Unit-test mocked booleans are not database evidence.

## After Mahad integrates real authentication/Fernet

Use Swagger /docs to register/login (same-origin cookie), then create a website:

```json
{"name":"Example","url":"https://example.com","contact_phone":"+923001234567"}
```

Run check and history for its returned ID. Capture 201 create/check; 200 get/list/
PATCH/history/delete; 400 invalid URL/empty name/duplicate; 404 absent ID; 401
without cookie; 403 logged in as a different owner. Log in separately with the
second account to prove ownership. Do not use test dependency overrides as live
authentication evidence. Use curl -v or browser network panel to show actual status
codes alongside uvicorn logs. For authenticated curl commands, obtain a cookie jar
using the agreed login route and enter credentials via a local file/prompt rather
than including real credentials in screenshots. Cookie jars must remain ignored.

Capture the stored encrypted phone and the API-decrypted same record. Use the
explicit PG16 psql binary, connecting to the project instance; passwords prompt:

```bash
/opt/homebrew/opt/postgresql@16/bin/psql -h 127.0.0.1 -p 55416 -U sitepulse -d sitepulse -c 'SELECT id, owner_id, contact_phone_encrypted FROM websites;'
/opt/homebrew/opt/postgresql@16/bin/psql -h 127.0.0.1 -p 55416 -U sitepulse -d sitepulse -c 'SELECT id, email, password_hash, role FROM users;'
```

Use dummy university demonstration accounts, never real personal records.
The encrypted field token is evidence, but do not reveal the Fernet key.
Do not present test fixture hashes as actual bcrypt implementation evidence.

## Both partners: required networking screenshots

1. Mahad's socket server/client: all four tests in PDF p3, with IPs and LOCAL/
   REMOTE or refusal. Fill the actual observed result table; keep connection open
   long enough to capture `netstat -anv -p tcp` on macOS or `ss -tnp` on Linux.
2. whoami from Muneeb's laptop and Mahad's laptop on the same Wi-Fi/hotspot.
3. Backend-to-DB TCP connection: after a health/database query, capture both ends
   as 127.0.0.1 in `lsof -nP -iTCP:5432` or `netstat -anv -p tcp`. During isolated
   testing use 55416 and label it provisional; final evidence must use 5432.
4. From Mahad's laptop run `nc -vz MUNEEB_LAN_IP 5432` (replace the placeholder),
   and record refusal. Confirm the application is actually using PG16, not 17.
5. Health true, then stop only the dedicated PG16 cluster, health false, restart
   and health true. Do not stop PostgreSQL 17 or unrelated services.
6. Cookie HttpOnly/SameSite strict/Secure false for HTTP, HS256 JWT header/expiry
   (redact token/signature), and explain signed tokens are readable, not encrypted.
7. Admin route: logged out 401; normal logged-in user 403; admin 200.
8. Register/login/logout/change-password plus old/new-password behavior as agreed
   in Mahad's auth contract; actual bcrypt hash and Fernet API/DB comparison.
9. GitHub commit log shows both partners' own identities and actual contributions.

Pending evidence is a blocker, not a screenshot to manufacture. The two-laptop
tests require Mahad's laptop and cannot be proven by a local mock.
