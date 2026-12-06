# Phase 1: remaining tests and screenshots

Mahad's PR #1 was reviewed and merged into phase1/backend on 6 December 2026
(merge d261861). The reviewed combined suite passed 79 tests against PostgreSQL
16.16, without skips. This guide covers real demonstrations still to capture.

## 1. Start the integrated application

On Muneeb's Mac, open Terminal:

```bash
cd ~/sitepulse
git pull --ff-only origin phase1/backend
.venv/bin/python -m pip install -r backend/requirements-dev.txt -r backend/requirements-auth.txt
.venv/bin/python -m backend.tests.run_postgres
.venv/bin/python -m uvicorn backend.app.team_app:app --host 0.0.0.0 --port 8000 --no-proxy-headers
```

Use **team_app:app** for the combined application. Keep this Terminal open.
Use a second Terminal tab for subsequent commands. If port 8000 is occupied,
identify its process before doing anything; do not stop another project's server.

The local .env must contain a valid JWT_SECRET (at least 32 bytes), FERNET_KEY,
COOKIE_SECURE=false, and SERVER_IP matching the tested server interface. Do not
replace an existing Fernet key: it protects already stored phone values.
The project database on Muneeb's Mac remains PG16 at 127.0.0.1:55416; PG17 owns
5432. See SETUP_MAC.md for restarting only the dedicated PG16 cluster after reboot.

Open http://127.0.0.1:8000/docs. Refresh to see auth, admin and network routes.
For each Swagger action: expand the route, select **Try it out**, enter fields,
then **Execute**. Record the actual response code and JSON.

## 2. Public health and logged-out responses

1. GET `/api/v1/health`: expect 200 and `data.database: true`.
2. POST `/api/v1/auth/logout`: clears any old browser cookie.
3. GET `/api/v1/auth/me`: expect 401.
4. GET `/api/v1/admin/users`: expect 401.

Capture **01-health-running**, **02-logged-out-401**. Include the URL, status and
JSON. On macOS use Command+Shift+4 to capture the relevant area; on Windows use
Win+Shift+S. Save real screenshots under ignored `evidence/`, not in Git.

## 3. Registration, login and normal-user role

1. POST `/api/v1/auth/register` with email `demo-user@example.com` and a password
   you choose locally (at least eight characters, at most 72 UTF-8 bytes): 201.
   If that demo email already exists, use another demo email consistently.
2. Repeat registration with the same email: 400.
3. POST `/api/v1/auth/login` with a wrong password: 401.
4. Log in with the correct password: 200.
5. GET `/api/v1/auth/me`: 200, role user.
6. GET `/api/v1/admin/users`: 403.

Capture **03-register-201**, **04-duplicate-400**, **05-login-and-me-200**,
**06-normal-user-admin-403**. Keep password inputs outside screenshots.

## 4. Website CRUD, validation, monitoring and history

While logged in as the first user:

1. POST `/api/v1/websites` with the following dummy form: 201. Note its real ID.

   ```json
   {"name":"Phase 1 demo","url":"https://example.com","contact_phone":"+923001234567"}
   ```

2. GET the list and GET `/api/v1/websites/{id}`: 200.
3. PATCH that ID with `{"name":"Updated demo"}`: 200.
4. POST `/api/v1/websites/{id}/check`: 201. Inspect available, resolved_ips,
   ip_address, http_status and response_time_ms. A real timeout/down result is a
   valid recorded observation; do not relabel it as a successful HTTP response.
5. GET `/api/v1/websites/{id}/history`: 200 with the saved check.
6. Try creating a website with an empty name, or URL `http://127.0.0.1`: 400.

Capture **07-website-create**, **08-update**, **09-monitor-and-history**,
**10-validation-400**. Leave the record in place until after encryption evidence.

## 5. Real encrypted database field and bcrypt hash

Keep the API's decrypted phone response visible. In another Terminal, run this
query for only the two dummy demonstration accounts. It reads local config
internally; it does not print the database password or either application key.
If you chose different demo emails, replace both filter values below.

```bash
cd ~/sitepulse
.venv/bin/python -c '
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app.database import get_engine
from backend.app.models import User, Website
emails = ["demo-user@example.com", "demo-admin@example.com"]
with Session(get_engine()) as db:
    for row in db.execute(select(User.id, User.email, User.password_hash, User.role).where(User.email.in_(emails))):
        print("USER:", tuple(row))
    query = select(Website.id, Website.contact_phone_encrypted).join(User).where(User.email.in_(emails))
    for row in db.execute(query):
        print("WEBSITE:", tuple(row))
'
```

Capture **11-bcrypt-and-fernet-at-rest** alongside **07-website-create** (same ID).
Expected: bcrypt hash and Fernet token in the database; plain dummy phone in API.
No key, database URL, plaintext password, or live JWT should appear in the report.

## 6. Ownership, admin, password change and logout

1. Register `demo-admin@example.com` with its own locally chosen password. It is
   initially a normal user. Log out of the first account and log into this one.
2. GET the first account's website ID: 403. Capture **12-ownership-403**.
3. In another Terminal, promote this dummy account locally:

   ```bash
   cd ~/sitepulse
   .venv/bin/python -m backend.app.auth.promote_admin demo-admin@example.com
   ```

4. GET `/api/v1/admin/users` using the same browser session: 200. Capture
   **13-admin-200**. The response must omit password hashes.
5. POST `/api/v1/auth/change-password` with that account's current/new passwords:
   200. Its browser session is cleared. GET `/auth/me`: 401.
6. Old-password login: 401; new-password login: 200. Capture response codes only,
   **14-password-change**.
7. POST logout, then GET `/auth/me`: 401. Capture **15-logout**.
8. Log into the first account again, DELETE its demo website: 200; GET it: 404.
   Capture **16-delete-and-404** after encryption evidence has been collected.

For cookie evidence, inspect the browser's cookie storage/network tools after
login: token, HttpOnly, SameSite Strict, path /, Secure false for Phase 1 HTTP.
Hide the cookie value. Capture **17-cookie-flags**.

To display JWT header/claims locally, copy your dummy session token into the
hidden prompt below. This is display-only decoding; the actual API verifies the
signature and expiry. It deliberately omits the token, signature and pwd marker.

```bash
.venv/bin/python -c 'import getpass,json,jwt; token=getpass.getpass("Dummy JWT (hidden): "); claims=jwt.decode(token,options={"verify_signature":False}); print(json.dumps({"header":jwt.get_unverified_header(token),"claims":{key:claims[key] for key in ("sub","iat","exp")},"lifetime_seconds":claims["exp"]-claims["iat"]},indent=2))'
```

Capture **18-decoded-jwt**. Explain: HS256 signs readable claims; Fernet encrypts
the phone. The configured token lifetime is 1200 seconds (20 minutes).

## 7. Database connection and real health true/false/true

With the API running, use another Terminal:

```bash
cd ~/sitepulse
curl -i http://127.0.0.1:8000/api/v1/health
lsof -nP -iTCP:55416
/opt/homebrew/opt/postgresql@16/bin/pg_ctl -D "$PWD/.local/pg16" stop -m fast
curl -i http://127.0.0.1:8000/api/v1/health
/opt/homebrew/opt/postgresql@16/bin/pg_ctl -D "$PWD/.local/pg16" -l "$PWD/.local/pg16.log" -o "-h 127.0.0.1 -p 55416 -k $PWD/.local/pgsocket" start
curl -i http://127.0.0.1:8000/api/v1/health
```

Capture **19-db-tcp**, **20-health-true-false-true**, with both TCP ends on
127.0.0.1. Stop only this dedicated cluster, never PG17.
Label port 55416 as provisional: the brief requires 5432 for final evidence.
If Mahad's Windows PG16 is verified on 127.0.0.1:5432, use his laptop as the final
server. SETUP_WINDOWS_MEMBER2.md includes its setup and connection commands.

## 8. Local TCP tests 1 and 3

Use a new Terminal for the socket server; leave the API in its own Terminal.

**Test 1:** start the loopback listener:

```bash
cd ~/sitepulse
.venv/bin/python -m backend.sockets.server --bind 127.0.0.1
```

In another Terminal:

```bash
cd ~/sitepulse
.venv/bin/python -m backend.sockets.client 127.0.0.1 --hold 30
```

While the client holds the connection, in another tab run `lsof -nP -iTCP:9000`.
Capture **21-socket-test1** and **22-established-tcp**: actual four endpoints,
LOCAL, loopback client IP. Stop this server with Ctrl+C.

**Test 3:** start the wildcard listener:

```bash
.venv/bin/python -m backend.sockets.server --bind 0.0.0.0
```

In another tab, replace the example by the real address from `ipconfig getifaddr en0`:

```bash
.venv/bin/python -m backend.sockets.client YOUR_MAC_LAN_IP --hold 30
```

Capture **23-socket-test3**: LOCAL and your own LAN client IP. A second terminal
on the same Mac does not establish that test 4 (a different device) passed.
GET `/api/v1/whoami` via 127.0.0.1: expect local. Capture **24-whoami-local**.

## 9. When Mahad is at another home

Current available setup: only Muneeb's Mac. Complete sections 1–8 now. Socket
tests 2/4, remote whoami and external DB refusal remain pending. Two Terminal
windows on one Mac still represent one machine. A separate-address VM is a
possible TA-approved substitute, but this Mac currently has very little free
disk space; do not attempt a new VM installation until adequate space is available.

The brief specifies both laptops on the same Wi-Fi/hotspot. Options:

- Meet anywhere convenient on the same Wi-Fi/hotspot later, or use an available
  second laptop on your Wi-Fi for the live concept demonstration and identify it.
- With TA approval, use a private VPN such as Tailscale between your two laptops
  from different homes. Record VPN addresses and label the method as a substitute.
- With TA approval, a VM with a separate network address may demonstrate the
  second-client concepts. A phone can supply remote browser/whoami evidence, but
  a browser alone does not run the Python socket client or complete all four cases.
- If no second independent client is available, finish local tests now and leave
  remote results pending. Do not replace REMOTE evidence with loopback output.

Tailscale setup references (official):
https://tailscale.com/docs/how-to/quickstart
https://tailscale.com/docs/how-to/connect-to-devices

For the VPN option after TA approval:

1. Install the official client on both laptops and place the two authorized test
   devices in the same private tailnet (invite Mahad using his own account).
2. Confirm each device's actual VPN IPv4 address in the app. Ensure the tailnet's
   policy allows the test traffic; a policy denial is not proof of DB binding.
3. Choose the server laptop. Prefer Mahad's if its PG16/5432 configuration is
   confirmed; Muneeb's PG16/55416 evidence still needs a port-5432 resolution.
4. Set SERVER_IP on the server to its VPN IP and restart the integrated API.
   Local whoami should be tested over 127.0.0.1; remote whoami uses the VPN IP.
5. **Test 2 substitute:** server binds socket listener to 127.0.0.1:9000. The
   other laptop runs the client against the server's VPN IP: connection refused.
6. Stop the listener and restart with --bind 0.0.0.0.
   **Test 4 substitute:** the other laptop targets the VPN IP: REMOTE, actual
   remote client IP. Hold 30 seconds and capture the established connection.
7. From the other laptop, GET `http://SERVER_VPN_IP:8000/api/v1/whoami`: remote.
8. From the Mac client use `nc -vz -w 5 SERVER_VPN_IP 5432`; from Windows use
   `Test-NetConnection SERVER_VPN_IP -Port 5432`. The DB should be unreachable
   while the API and socket service are demonstrably reachable. Record refusal
   or timeout exactly; investigate a policy/firewall timeout rather than calling
   it the brief's expected connection-refused result.

Windows client commands use `.venv\Scripts\python.exe`; Mac commands use
`.venv/bin/python`. On both, the module is `backend.sockets.client`.
Replace SERVER_VPN_IP/YOUR_MAC_LAN_IP placeholders with actual addresses.

Capture **25-socket-test2**, **26-socket-test4**, **27-whoami-remote**,
**28-db-refused-remote**, and the connection's four endpoint values. Report
whether these were same-LAN tests or TA-approved VPN/VM/device substitutes.

## 10. Finish the report

Fill the four-test table with observed results, machine/IP labels and screenshot
names. Explain the socket four-tuple, listen versus accept, loopback versus LAN
source IP, bind scope, and why the DB is local-only. Include both partners' real
GitHub contributions and PR #1. Keep outstanding cases explicitly pending until
performed. No frontend, Nginx, VM deployment or Phase 3 tests are required here.
