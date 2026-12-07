# Terminal-only setup on Muneeb's Mac

No VS Code is required. Python 3.12 and PostgreSQL 16.16 are now installed on
Muneeb's Mac. All commands below are run from `cd ~/sitepulse`.

## Already configured on Muneeb's Mac

- Project .venv has backend/auth dependencies; 79 combined tests passed, including real PostgreSQL.
- The password-protected project cluster is `.local/pg16`, running on 127.0.0.1:55416.
- Application/test databases are `sitepulse` and `sitepulse_test`, owned by the
  non-superuser sitepulse database role. Local credentials are in ignored,
  permission-protected .env/.local files; they were never printed or committed.
- PostgreSQL 17 remains on 5432. The temporary test API was stopped after checks.
- Do not run initdb again. Start the API and run all tests with:

```bash
cd ~/sitepulse
.venv/bin/python -m backend.tests.run_postgres
.venv/bin/python -m uvicorn backend.app.team_app:app --host 0.0.0.0 --port 8000 --no-proxy-headers
```

After a reboot, start only the existing dedicated cluster first:

```bash
cd ~/sitepulse
/opt/homebrew/opt/postgresql@16/bin/pg_ctl -D "$PWD/.local/pg16" -l "$PWD/.local/pg16.log" -o "-h 127.0.0.1 -p 55416 -k $PWD/.local/pgsocket" start
```

The remaining sections are a fresh-setup reference for another laptop. Do not
start another Homebrew installation if one is already running; do not stop PG17.

## 1. Python

The initial implementation uses an isolated `.venv` created with an available
bundled Python 3.12. It does not depend on Homebrew finishing. Verify:

```bash
cd ~/sitepulse
.venv/bin/python --version
.venv/bin/python -m pip install -r backend/requirements-dev.txt
.venv/bin/python -m pytest -q
```

On another laptop or to recreate the environment after Homebrew finishes:

```bash
cd ~/sitepulse
/opt/homebrew/opt/python@3.12/bin/python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
```

Install backend/requirements-auth.txt as well as requirements-dev.txt for the
integrated app. Mahad's production PyJWT/bcrypt/Fernet dependencies are included
there. The initial requirements-tested.txt snapshot covers the original baseline;
auth dependencies must still be installed separately.
For the exact tested versions, install `backend/requirements-tested.txt` instead
of the version ranges in requirements-dev.txt.

## 2. PostgreSQL 16, isolated from the existing PostgreSQL 17

Wait for the existing brew install to finish. Verify using the explicit binary,
not bare `psql` (which currently resolves to 17):

```bash
/opt/homebrew/opt/postgresql@16/bin/postgres --version
lsof -nP -iTCP:5432 -sTCP:LISTEN
lsof -nP -iTCP:55416 -sTCP:LISTEN
```

If 55416 is free, create a NEW project-specific cluster. Run initdb only once and
choose a fresh local admin password at its prompt. `.local/` is ignored by Git.
The server listens on IPv4 loopback only; host authentication requires passwords.

```bash
cd ~/sitepulse
mkdir -p .local/pgsocket
/opt/homebrew/opt/postgresql@16/bin/initdb -D "$PWD/.local/pg16" -U sitepulse_admin -A scram-sha-256 -W
/opt/homebrew/opt/postgresql@16/bin/pg_ctl -D "$PWD/.local/pg16" -l "$PWD/.local/pg16.log" -o "-h 127.0.0.1 -p 55416 -k $PWD/.local/pgsocket" start
/opt/homebrew/opt/postgresql@16/bin/createuser -h 127.0.0.1 -p 55416 -U sitepulse_admin -P sitepulse
/opt/homebrew/opt/postgresql@16/bin/createdb -h 127.0.0.1 -p 55416 -U sitepulse_admin -O sitepulse sitepulse
/opt/homebrew/opt/postgresql@16/bin/createdb -h 127.0.0.1 -p 55416 -U sitepulse_admin -O sitepulse sitepulse_test
```

These programs prompt for the admin password; createuser also asks for the new
sitepulse role password. No password is stored in the command history.
Do not run `brew services start postgresql@16` with 17 already on port 5432.

**Port 55416 is an isolated development workaround only.** The university brief
requires 5432 for submission. PostgreSQL 17 must remain undisturbed until the
user agrees an arrangement with any affected projects. A dedicated test laptop
where 5432 is free is another option. The code's default/example remains 5432.
The final port-5432 database demonstration is pending, not a passed requirement.

## 3. Local config and database schema

```bash
cd ~/sitepulse
cp -n .env.example .env
open -e .env
```

TextEdit is sufficient. In .env, replace DATABASE_URL with your locally chosen
credentials and port 55416 while using the isolated server. URL-encode special
characters in the password. Set SERVER_IP to the Wi-Fi/hotspot IP reported by
`ipconfig getifaddr en0` (use the active interface if different). Set
SERVER_HOSTNAME to your chosen laptop name. Mahad supplies JWT_SECRET and
FERNET_KEY locally; do not reuse example strings. Keep COOKIE_SECURE=false for
plain HTTP Phase 1. Do not paste .env into chat or include it in screenshots.

```bash
.venv/bin/python -m backend.init_db
.venv/bin/python -m uvicorn backend.app.team_app:app --host 0.0.0.0 --port 8000 --no-proxy-headers
```

Open [Swagger](http://127.0.0.1:8000/docs). Mahad's PR #1 is now merged: use
team_app:app and configure valid local JWT_SECRET/FERNET_KEY values. Public health
works without login; protected routes require the real login cookie. Follow
FINAL_PHASE1_TEST_GUIDE.md for registration, login and the remaining screenshots.

## 4. Real PostgreSQL integration tests

Use a dedicated database with a name ending `_test`. Tests create a randomly
named isolated schema and drop only that schema afterward, never application
tables. The following prompts without putting the URL/password in shell history:

```bash
cd ~/sitepulse
read -s 'TEST_DATABASE_URL?Test DB URL (postgresql+psycopg2://.../sitepulse_test): '
export TEST_DATABASE_URL
echo
.venv/bin/python -m pytest -q
unset TEST_DATABASE_URL
```

For the configured local environment, `.venv/bin/python -m backend.tests.run_postgres`
derives the separate `sitepulse_test` URL from .env without displaying it. An
explicit TEST_DATABASE_URL overrides this. It never runs tests against the
application database; the fixture still enforces local host, _test suffix and PG16.

Tests refuse a nonlocal driver/host, non-test database name, or non-16 server.
Do not use a production database. If TEST_DATABASE_URL is unset, database-dependent
integration tests are explicitly skipped; unit tests do not claim ORM/DB success.

## 5. Stop/start only the dedicated SitePulse server

After confirming this is your project-specific cluster (not PG17):

```bash
/opt/homebrew/opt/postgresql@16/bin/pg_ctl -D "$PWD/.local/pg16" stop -m fast
curl -i http://127.0.0.1:8000/api/v1/health
/opt/homebrew/opt/postgresql@16/bin/pg_ctl -D "$PWD/.local/pg16" -l "$PWD/.local/pg16.log" -o "-h 127.0.0.1 -p 55416 -k $PWD/.local/pgsocket" start
curl -i http://127.0.0.1:8000/api/v1/health
```

Health must say database false, then true, against this server. This does not
replace the required final test on 5432. If init_db refuses version 17, correct
DATABASE_URL instead of changing/stopping the existing server.
