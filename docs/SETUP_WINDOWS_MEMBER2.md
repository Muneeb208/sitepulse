# Member 2 Phase 1 setup on Windows

Use PowerShell from the project root. You can use Notepad to edit the ignored
.env file and FastAPI's browser-based /docs to test the API.

## Python and PostgreSQL

1. Use Python 3.12 in a virtual environment. With the Windows Python launcher,
   run the following. If using a project-local environment supplied by a
   workspace runtime, point `$python` at that environment's python.exe instead.

   ```powershell
   py -3.12 -m venv .venv
   $python = '.\.venv\Scripts\python.exe'
   & $python --version
   & $python -m pip install -r backend/requirements-tested.txt -r backend/requirements-auth.txt
   ```

2. Use PostgreSQL 16 at **127.0.0.1:5432**. Check port 5432 before installing or
   starting an instance. In its data directory set `listen_addresses = '127.0.0.1'`
   and `port = 5432` in postgresql.conf. When using EDB's Windows installer,
   restart that PostgreSQL 16 service after the edit. Use password authentication
   (SCRAM-SHA-256) and leave unrelated services alone. In psql as a local server
   administrator, set up the application role and the two databases.

   ```sql
   CREATE ROLE sitepulse LOGIN;
   \password sitepulse
   CREATE DATABASE sitepulse OWNER sitepulse;
   CREATE DATABASE sitepulse_test OWNER sitepulse;
   SHOW server_version;
   SHOW listen_addresses;
   SHOW port;
   ```

3. If .env does not exist, copy .env.example to .env. Set DATABASE_URL with
   your local URL-encoded password, port 5432 and database sitepulse. Set
   SERVER_IP to this laptop's Wi-Fi/hotspot IPv4 address (`ipconfig`) and
   COOKIE_SECURE=false for the Phase 1 HTTP demo. Generate a JWT secret using
   `secrets.token_urlsafe(48)` and a Fernet key using `Fernet.generate_key()`.
   Enter or write secrets locally. Keep the Fernet key stable for existing rows.

4. Initialize the shared schema, run the suite with the dedicated test database,
   and start the integrated app.

   ```powershell
   & $python -m backend.init_db
   & $python -m backend.tests.run_postgres
   & $python -m uvicorn backend.app.team_app:app --host 0.0.0.0 --port 8000 --no-proxy-headers
   ```

## Auth demonstration

Open http://127.0.0.1:8000/docs. Register a dummy user, log in, and call
`/api/v1/auth/me`. Register a second dummy account and change that account's
role through the local database using the terminal command below. Compare
`GET /api/v1/admin/users` while logged out (401), logged in as a normal user
(403), and logged in as the admin (200). Check role changes with an already
issued cookie.

```powershell
& $python -m backend.app.auth.promote_admin admin@example.com
```

Emails are normalized and lowercased. Registration and new passwords require
at least eight characters and at most 72 UTF-8 bytes. Login verifies a bcrypt
hash. The HttpOnly, SameSite=Strict cookie holds a signed HS256 JWT with a
20-minute lifetime. Logout expires the browser cookie. If someone has already
copied the token, it stays usable until expiry or a password change. Password
change clears the cookie and invalidates existing tokens for that account. It
uses a keyed marker derived from the current bcrypt hash without putting the
hash itself in the JWT. The server checks the role in PostgreSQL.

Use the normal dummy account to make a website with a dummy contact phone.
Compare the ciphertext in PostgreSQL to the decrypted API response. Show the
cookie flags and decoded JWT claims with the token value and signature redacted.
Show a health query with the database running, then stop only this project's
PG16 instance, repeat the query, and restart it. Capture the API-to-database
TCP connection using `netstat -an -p tcp | Select-String ':5432'`.

## Four TCP socket cases

Join both laptops to the same Wi-Fi or hotspot and read the server laptop's
current LAN address with `ipconfig`. Run tests 1 and 2 with the first listener.
Use Ctrl+C to stop it and rerun with the wildcard listener for tests 3 and 4.

```powershell
& $python -m backend.sockets.server --bind 127.0.0.1
& $python -m backend.sockets.server --bind 0.0.0.0
```

Run the client in a second terminal or on your partner's laptop using its own
Python and the same client file. The client sends a message and prints the
server's reply with the four TCP endpoints and the classification.

```powershell
& $python -m backend.sockets.client 127.0.0.1 --hold 30
$lan = Read-Host 'Server laptop LAN IPv4 address'
& $python -m backend.sockets.client $lan --hold 30
```

| Test | Server binds to | Client runs on | Client target | Expected |
|---|---|---|---|---|
| 1 | 127.0.0.1 | Server laptop | 127.0.0.1 | LOCAL with loopback client IP |
| 2 | 127.0.0.1 | Partner laptop | Server LAN IP | Connection refused |
| 3 | 0.0.0.0 | Server laptop | Server LAN IP | LOCAL with the server's LAN client IP |
| 4 | 0.0.0.0 | Partner laptop | Server LAN IP | REMOTE with partner's client IP |

While a successful client is holding the connection, capture
`netstat -an -p tcp | Select-String ':9000'` with an ESTABLISHED row. On the
server laptop call whoami over loopback. On the partner laptop call whoami via
the server's LAN IP and test port 5432. In a partner PowerShell window, set
`$lan` to the server laptop's current LAN address before these commands.

```powershell
curl.exe "http://${lan}:8000/api/v1/whoami"
Test-NetConnection $lan -Port 5432
```

Keep actual screenshots and the filled result table in ignored evidence/.
Leave pending cases marked pending until the second laptop performs them.
