# Phase 1 ownership and integration checklist

| Owner | Files / responsibility | State |
|---|---|---|
| Muneeb | config.py, database.py, models.py, schemas.py, ports.py, main.py | Implemented; PostgreSQL 16 configured on 55416 |
| Muneeb | websites.py, monitoring.py, init_db.py, tests, backend requirements | Implemented; 69 tests passed including real PG16 |
| Muneeb | API_CONTRACT.md, docs, README, .env.example | Shared integration baseline |
| Mahad | auth/, security/, middleware/, whoami.py, team_app.py | Implemented; PR #1 reviewed and merged on 6 December 2026 |
| Mahad | backend/sockets/server.py, client.py, socket tests | Implemented; local socket tests 1/3 verified; remote 2/4 pending |
| Mahad | requirements-auth.txt, own auth/integration tests/docs | Implemented; combined suite: 79 passed, no skips |
| Both | Review shared contract, integrate partner branch, two-laptop evidence | Code integrated; local evidence captured on 7 December; remote-device and final 5432 evidence pending |

Muneeb does not edit or commit Mahad's implementation. Mahad imports the shared
models and dependencies rather than creating a second Base/User. He composes the
application in team_app.py so both people can work without editing main.py.
If a shared field must change, agree it first and have Muneeb update this baseline.
Do not claim Phase 1 complete until all items in docs/REQUIREMENTS.md pass.

## One-day order

1. Review shared contract; Mahad starts partner files from Muneeb's shared commit.
2. Completed locally: Homebrew installation, isolated PostgreSQL 16 tests and live health true/false/true; PostgreSQL 17 remains active.
3. Completed: reviewed Mahad's auth/Fernet/admin/whoami/socket implementation and preserved his three commits.
4. Completed: integrated composition and passed 79 combined tests, including real cookie auth and encrypted website CRUD on PostgreSQL 16. Manual screenshots remain.
5. Agree a safe final port-5432 arrangement; do not stop existing projects casually.
6. Both laptops on Wi-Fi/hotspot: gather required screenshots and fill report table.

## Separate Git identities

Mahad runs on his own laptop/account after reviewing this branch:

```bash
git fetch origin
git switch -c phase1/auth-sockets origin/phase1/backend
git config user.name
git config user.email
gh api user --jq .login
```

He commits only his own files and opens/reviews his own changes. Muneeb stays on
phase1/backend; nobody changes the other's GitHub identity or global Git settings.
If a partner branch already exists, merge the shared baseline into it rather than
overwriting it. Both review actual diff before integrating; no force push.
