# SitePulse — Phase 1 backend

Computer Networks university project. Muneeb's FastAPI/PostgreSQL foundation,
owned website CRUD, safe manual HTTP monitoring and history. No frontend.

Use Python 3.12, PostgreSQL 16, SQLAlchemy 2 + psycopg2-binary. No SQLite runtime
or test-database substitute. Configuration is loaded from the repository .env
via python-dotenv. Nothing connects, initializes tables or seeds users at import.

```bash
cd ~/sitepulse
.venv/bin/python -m pip install -r backend/requirements-dev.txt
.venv/bin/python -m pytest -q
```

`backend/requirements-tested.txt` pins the exact runtime and test package versions
used in the recorded run; install it instead for the same dependency versions.

On Muneeb's Mac, Python 3.12 and PostgreSQL 16.16 are installed. The isolated
SitePulse database is running on 127.0.0.1:55416 and local .env is configured
(ignored by Git). PostgreSQL 17 remains on 5432. The university port-5432
requirement remains pending until a safe arrangement is made.

Run all 69 tests, including real database integration, without exposing credentials:

```bash
.venv/bin/python -m backend.tests.run_postgres
```

For a fresh setup, database commands, TextEdit configuration and startup, follow
[the Mac setup guide](docs/SETUP_MAC.md). Do not initialize the existing cluster again.

Once the local .env points to PostgreSQL 16:

```bash
.venv/bin/python -m backend.init_db
.venv/bin/python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --no-proxy-headers
```

[Swagger](http://127.0.0.1:8000/docs), [health](http://127.0.0.1:8000/api/v1/health).
Health uses the same success/data/error envelope as other API routes. Set
SERVER_IP to your LAN IP for partner tests. PostgreSQL reachability is true only
for a responding PostgreSQL 16 server; an unavailable or wrong-major DB is false.

**Partner integration pending:** default protected routes return 401. Mahad owns
JWT/bcrypt/Fernet/role middleware/whoami/sockets; none are implemented as a bypass
here. He supplies a verified Principal dependency, Fernet adapter and routers
through create_app in his own team_app.py. See the [shared contract](API_CONTRACT.md).
Phone encryption tests use a test-only Fernet fixture, not Mahad's production code.

Website checks allow public HTTP/HTTPS on default ports only, validate all DNS
answers, pin a validated address, verify TLS, ignore proxies, never follow
redirects or download bodies, and enforce an eight-second total probe deadline.
They record DNS/IP, initial HTTP code, elapsed milliseconds and sanitized failures.
Checks are manual; no background scheduler or later-phase infrastructure.

Read [ownership and tasks](TASKS.md), [requirements](docs/REQUIREMENTS.md),
[real test results](docs/TEST_RESULTS.md), and [evidence still required](docs/EVIDENCE.md).
PostgreSQL API tests skip explicitly unless a dedicated local TEST_DATABASE_URL
is provided (database name must end `_test`); see setup for a safe prompt.

Never commit .env, keys, passwords, cookie jars or database data. Commit only your
own work, on your own branch/identity; coordinate shared schema changes before
editing them. Both partners must review their own implementation and integrated
behavior before claiming Phase 1 complete.
