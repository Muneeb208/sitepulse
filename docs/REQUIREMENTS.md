# Requirements traceability

Sources read locally: Project_Phase1.pdf (6 pages, ITU CN Project 01) and Backend
Basics.html (teaching guide). Website records are SitePulse's form resource.
Backend Basics illustrates success/data/error envelopes, proper verbs/statuses
and 422-to-400 validation; its generic /records examples are not a required name.

| Brief reference | Requirement | Implementation / remaining evidence |
|---|---|---|
| p2 section 2 | Python 3.12; fixed libraries; API 8000 | Backend and auth requirements installed; integrated team_app on 8000 |
| p2 3.1 | Versioned REST, GET/POST/PATCH/DELETE; status/envelope | Implemented and covered by 79 combined tests; manual status screenshots pending |
| p2 3.1 | Login POST /api/v1/auth/login | Implemented in Mahad's auth router; PR #1 reviewed and merged |
| p2 3.1 | Pydantic; invalid input 400 | exception handler + foundation tests |
| p2 3.1 | Health hostname/env IP/database boolean | Real PG16 health true/false/true verified on isolated 55416; final 5432 evidence pending |
| p2 3.2 | PostgreSQL16/SQLAlchemy/psycopg2-binary | database.py/models.py/init_db.py; tested on PostgreSQL 16.16; no SQLite fallback |
| p2-4 3.3 | TCP server/client 9000; four tests; active connection | Implemented; actual local cases 1/3 verified; second-device 2/4 pending |
| p4 3.4 | whoami local/remote; FastAPI bound 0.0.0.0 | Implemented and tested; actual remote-device screenshot pending |
| p4 3.5 | DB 127.0.0.1:5432 only; TCP connection evidence | Existing PG17 owns 5432; isolated16 test port is provisional, not requirement completion |
| p4 3.5 | Partner DB connection refused; DB true then false | Local PG16 true/false and TCP link verified on 55416; partner/refusal and final 5432 pending; do not stop PG17 |
| p4-5 3.6 | HS256 15-30min; cookie flags; auth/me; bcrypt | Implemented and tested; 20min lifetime; manual cookie/JWT screenshots pending |
| p4-5 3.6 | Middleware user/admin; 401/403/admin route | Implemented and tested; ownership remains checked independently |
| p4-5 3.6 | Sensitive field Fernet; secrets via dotenv; no Git secrets | Production adapter integrated/tested; actual row/API screenshot still to gather |
| p5 3.7 | Both partners' own commits | Both identities verified; Mahad80's three commits preserved in merged PR #1 |
| p5 section 4 | Evidence REST/JWT/encryption/network/database | docs/EVIDENCE.md; no screenshots or live evidence fabricated |
| p6 section 5 | Five networking questions | Both partners must explain socket four-tuple, accept/listen, source IP, bind scope, local DB boundary |
| p6 section 6 | register/login/logout/change password; saved forms | Implemented; real PostgreSQL and integrated auth tests passed; manual evidence pending |
| User scope | Availability/DNS/IP/status/time/history; safe manual checks | monitoring.py + safety tests + history route |

Frontend, VM, Nginx, Docker, rate limiting/429 and firewall-vs-HTTP comparisons
belong to later phases and are intentionally out of scope today.
