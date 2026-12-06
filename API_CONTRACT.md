# SitePulse Phase 1 shared contract v1

Status, 6 December 2026: Mahad's implementation was reviewed and merged in PR #1.
Run backend.app.team_app:app for the integrated application. The combined suite
passes 79 tests. See docs/FINAL_PHASE1_TEST_GUIDE.md for remaining manual evidence.

Member 1 (Muneeb) owns this contract, shared ORM/schema/foundation and website code.
Mahad owns authentication, role middleware, Fernet implementation, whoami and sockets.
Agree shared changes before implementation. Website records are the project's form
records; `/api/v1/records` in the teaching HTML/PDF is an illustrative resource name.
The only mandated auth path is `POST /api/v1/auth/login`.

## Response format

All application API responses, including health, use:

```json
{"success": true, "data": {}, "error": null}
```

```json
{"success": false, "data": null, "error": "not logged in"}
```

`error` is a string, not a list/object. Lists go directly in `data`. Delete returns
`data: null` with 200. Input/body/path/query validation returns 400, never 422.
201 means a website or monitoring result was saved. A target being down still
creates a monitoring result (201); its `available` is false. 401 means not logged
in, 403 means an authenticated user cannot access that website, 404 means missing.
Duplicate per-owner URL/other database constraint conflicts return 400. Internal
errors return 500 without database messages, input values or tracebacks.
Docs and OpenAPI are developer pages and are not wrapped.

## Implemented routes (Muneeb)

All website routes require Mahad's verified cookie authentication. Every single
website operation checks ownership, including check and history; admins have no
implicit access to other users' websites. The list only shows the caller's data.
No owner ID, timestamp, status or encrypted field is accepted from a client.

| Method | Path | Input | Success |
|---|---|---|---|
| GET | `/api/v1/health` | none, public | 200: hostname, ip, database |
| POST | `/api/v1/websites` | name, url, optional contact_phone | 201: website |
| GET | `/api/v1/websites` | limit=50 (1..100), offset=0 (>=0) | 200: website list, ID ascending |
| GET | `/api/v1/websites/{id}` | integer ID | 200: website |
| PATCH | `/api/v1/websites/{id}` | at least one create field | 200: website |
| DELETE | `/api/v1/websites/{id}` | integer ID | 200: null |
| POST | `/api/v1/websites/{id}/check` | no body | 201: monitoring result |
| GET | `/api/v1/websites/{id}/history` | limit/offset as above | 200: results, newest first |

Create/PATCH: `name` trimmed, 1..100 characters; URL max 2048, absolute HTTP/HTTPS,
ASCII public DNS or public IP, only scheme's default port, no userinfo/fragments,
controls or backslashes. Extra fields rejected. `contact_phone` is optional/null,
7..30 characters, optional leading `+`, digits/spaces/parentheses/hyphens.
PATCH null phone clears it; name/url cannot be null. URL is canonicalized.
Creating/changing a record does not make a network request; DNS policy is enforced
again at check time. A public-looking name that resolves privately produces
`unsafe_target`, without a connection to the private address.

Website output: `id`, `owner_id`, `name`, `url`, decrypted `contact_phone` or null,
`created_at`, `updated_at` (PostgreSQL timezone-aware timestamps). Ciphertext is
never returned. Password hashes never appear in website responses.

Monitoring output: `id`, `website_id`, `checked_url` (immutable URL snapshot),
`checked_at`, `available`, `resolved_ips`, `ip_address` (selected public address),
`http_status` or null, `response_time_ms`, `error` or null.

Availability means HTTP 200..399 from the initial URL. A redirect is recorded as
that 3xx status; its destination is never requested. HTTP 4xx/5xx means unavailable
with the actual code and null transport error. TLS/network failure is
`connection_error`; DNS failure is `dns_error`; deadline is `timeout`; blocked
address/URL is `unsafe_target`. DNS A and AAAA are checked together; any non-public
answer blocks the request. The HTTP client uses exactly one validated address,
never resolves again, verifies TLS certificates/hostname against certifi roots, ignores proxies
and netrc, accepts no client headers, reads no body, and follows no redirects.
DNS deadline 2 seconds (+0.1 scheduling margin), HTTP total 5/connect 3/read 3,
whole probe 8 seconds. Times include DNS, connect, TLS and headers, not body.
No scheduled monitoring, ICMP, port scanning or automatic retry in Phase 1.

Health data: `{"hostname":"...","ip":"...","database":true}`.
Hostname comes from SERVER_HOSTNAME (OS hostname fallback); IP is SERVER_IP from
env, never hostname resolution. Database is a JSON boolean, true only when
PostgreSQL 16 responds to SELECT 1; failures/wrong major return false with HTTP 200.

## Shared database (do not duplicate User/Base)

Import `Base`, `get_db` from `backend.app.database`; import `User`, `Website`,
`MonitoringResult` from `backend.app.models`. Use the supplied request Session,
parameterized ORM queries and explicit commits. Exceptions roll back the session.

| Table | Columns / constraints |
|---|---|
| users | integer id PK; email varchar(254) unique/indexed; password_hash varchar(128); role user/admin default user; created_at timestamptz |
| websites | integer id PK; owner_id FK users.id ON DELETE CASCADE/indexed; name varchar(100); url varchar(2048); contact_phone_encrypted nullable text; created_at/updated_at timestamptz; unique(owner_id,url) |
| monitoring_results | integer id PK; website_id FK websites.id ON DELETE CASCADE/indexed; checked_url varchar(2048); checked_at timestamptz/indexed; available bool; resolved_ips JSON; ip_address nullable varchar(45); http_status nullable integer 100..599; response_time_ms nonnegative float; error nullable varchar(100) |

Mahad normalizes emails before writing/looking up users. Password_hash contains
only bcrypt output. New registrations must always use role=user (never trust
client-supplied role). Muneeb does not seed users/admins or implement registration.
Fernet phone storage is URL-safe token text; no plaintext phone column exists.
Keep the Fernet key stable outside Git; changing it makes old records unreadable.
`init_db` creates tables explicitly, refuses non-16 servers, and does not migrate
existing schemas. Coordinate schema edits; no migration framework needed today.

## Mahad integration: separate files, no edits to Muneeb's routes

Mahad adds his own `backend/app/team_app.py` composition module, auth/security/
middleware/whoami modules, socket server/client and `requirements-auth.txt`.
Composition example (these modules now exist; team_app.py also installs the
admin router and role middleware):

```python
from .main import create_app
from .auth.dependencies import require_user
from .auth.router import router as auth_router
from .security.fernet import phone_cipher
from .whoami import router as whoami_router

app = create_app(current_user_dependency=require_user,
                 phone_cipher=phone_cipher,
                 partner_routers=(auth_router, whoami_router))
# Install Mahad's role middleware here; its 401/403 must use the envelope.
```

Run integrated app with `uvicorn backend.app.team_app:app --host 0.0.0.0 --port 8000`.
`require_user` is a normal FastAPI dependency and may itself depend on Request and
`get_db`. It verifies cookie token signature/expiry, loads the current DB user,
and returns `Principal(id=user.id, role=user.role)` from `backend.app.ports`.
Raise `HTTPException(401, 'not logged in')` for missing/invalid/expired tokens;
403 for authenticated users failing a role rule. Do not trust roles solely from
an old token if the database role changed. No X-User-ID or development auth bypass.

`PhoneCipher` Protocol in ports.py requires `encrypt(plaintext: str) -> str` and
`decrypt(ciphertext: str) -> str`. Mahad's cryptography.Fernet adapter encodes/
decodes UTF-8 and obtains FERNET_KEY through python-dotenv. Inject the instance
at composition; do not add encryption to websites.py or models.py. A non-null
phone requires this adapter; until it exists that operation fails closed (500),
never stores plaintext. Test-only encryption adapters are not production modules.

Default `backend.app.main:app` deliberately returns 401 for website requests.
It is the foundation, not a completed authentication system.

### Partner-owned routes (implemented and reviewed in PR #1)

| Method | Route | Requirement |
|---|---|---|
| POST | `/api/v1/auth/register` | email/password; 201; role always user |
| POST | `/api/v1/auth/login` | email/password; 200; Set-Cookie token |
| POST | `/api/v1/auth/logout` | 200; clear token cookie using same flags/path |
| POST | `/api/v1/auth/change-password` | current_password/new_password; authenticated; 200 |
| GET | `/api/v1/auth/me` | authenticated; 200: id,email,role |
| GET | `/api/v1/admin/users` | role middleware; 401/403/200; no hashes |
| GET | `/api/v1/whoami` | client_ip, server_ip, classification local/remote |

JWT: PyJWT HS256, fixed algorithm, 20-minute expiry; `sub` string user ID, `iat`,
`exp`; verify every protected request. Cookie name `token`, HttpOnly, SameSite
strict, path `/`, secure=COOKIE_SECURE (false on Phase 1 plain HTTP). Never store
tokens in localStorage. Mahad owns password validation/bcrypt limitations, auth
tests, cookie flags, role middleware/admin seed process and token invalidation
decision for password changes. Document final choices before integration review.
Whoami uses request.client.host, SERVER_IP and loopback/server-IP classification,
not client-supplied forwarded headers; run uvicorn with `--no-proxy-headers` for
direct laptop tests. TCP server/client port 9000 and four required tests are his.

Secrets: DATABASE_URL, JWT_SECRET, FERNET_KEY only in local environment/.env.
No credentials, cookies or keys in commits, logs, screenshots or API errors.
