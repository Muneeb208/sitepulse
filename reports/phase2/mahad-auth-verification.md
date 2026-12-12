# Phase 2 — Mahad authentication verification

Status: **Pending live VM verification and Member 2 review/commit.**

## Execution record

- Date: 2026-12-11 02:45:53 PKT (2026-12-10 21:45:53 UTC).
- Environment: ChatGPT isolated Linux x86_64 runtime, Python 3.13.5; not Mahad's Lenovo or Muneeb's Mac.
- Target: VM1 Nginx, `http://192.168.51.10` (host-only lab network).
- Command (from the repository root): `python deploy/phase2/auth_smoke.py http://192.168.51.10`
- Script syntax compilation: passed (`python -m py_compile deploy/phase2/auth_smoke.py`).
- Deployment execution: exit 2, preflight network request did not complete; 0/10 checks verified. No registration request was attempted.

Actual sanitized output from the isolated runtime:

```text
UTC: 2026-12-10T21:45:53+00:00
Environment: Linux x86_64 Python 3.13.5
Origin: http://192.168.51.10
PENDING preflight logged-out profile: network request did not complete; 0/10 verified.
```

| Check | Expected | Actual VM result |
|---|---|---|
| Logged-out preflight | 401 | Pending — network request did not complete |
| Register disposable user | 201 | Not run |
| Sign in | 200 | Not run |
| `/api/v1/auth/me`: matching ID, email and role `user` | 200 | Not run |
| Change password | 200 | Not run |
| Session ended after password change | 401 | Not run |
| Old password rejected | 401 | Not run |
| Sign in with new password | 200 | Not run |
| Sign out | 200 | Not run |
| Profile rejected after sign-out | 401 | Not run |

The script was prepared against `backend/app/auth/router.py` and the existing Phase 2 Nginx configuration on `main`. It uses an in-memory cookie jar, generated disposable credentials, direct HTTP requests without redirects or environment proxies, and logs only check names/status codes. The account remains in the lab database if registration succeeds. No production credentials are required or recorded. These are session-flow checks, not a claim that logout revokes every copied JWT server-side.

## Run from Muneeb's Mac

With the branch available locally and both lab VMs running, use a separate worktree or a clean checkout of the branch. From its repository root:

```bash
curl --noproxy '*' --connect-timeout 5 -fsS http://192.168.51.10/api/v1/health
python3.12 deploy/phase2/auth_smoke.py http://192.168.51.10
```

Record the exact sanitized output, date, client environment, and exit code here. Exit 0 means all ten passed, exit 1 means a response assertion failed, and exit 2 means a network request did not complete. Do not replace the pending result until the real run is available. The Mac's lab bridge must be configured with its documented `192.168.51.1/24` address; do not change unrelated network settings.

## Git identity and submission

The connected GitHub account in this session was `Muneeb208`, not `Mahad80`. Mahad's local Git identity and linked email could not be verified. No branch, commit, push or pull request was created in this session. Mahad must review the files and commit them using his own verified GitHub account/email. The shared `Phase2_Report.pdf` has not been modified.

## Mahad's Windows connectivity verification

Recorded: 2026-12-11T03:11:00.8320600+05:00
Environment: Lenovo Windows laptop
Command: Test-NetConnection 192.168.51.10 -Port 80

- PingSucceeded: True
- Round-trip time: 11 ms
- TcpTestSucceeded: False
- Live authentication verification: Pending on Muneeb's Mac.

