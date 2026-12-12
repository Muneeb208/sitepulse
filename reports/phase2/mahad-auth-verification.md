# Phase 2 authentication verification

Mahad (Mahad80) authored the authentication smoke script and recorded the
Windows connectivity check in [PR #7](https://github.com/Muneeb208/sitepulse/pull/7).
The checked-in script ran on Muneeb’s Mac on **13 December 2026 PKT**.

**Result:** 10/10 authentication checks passed through the two VMs over
temporary SSH forwarding. The direct host-only run could not reach VM1 and
verified 0/10 checks. The original Phase 2 report separately records the
successful direct Mac-to-VM1 deployment demonstration on 10 December.

## Direct Mac attempt

Command: `python3.12 deploy/phase2/auth_smoke.py http://192.168.51.10` (exit 2).
The Mac's host-only bridge was down. No registration request was attempted.

```text
UTC: 2026-12-12T21:22:27+00:00
Environment: Darwin arm64 Python 3.12.16
Origin: http://192.168.51.10
PENDING preflight logged-out profile: network request did not complete; 0/10 verified.
```

## Mac run through the two VMs

Command: `python3.12 deploy/phase2/auth_smoke.py http://127.0.0.1:18801` (exit 0).
The loopback endpoint forwarded over SSH to a temporary Nginx listener on
`25051-web`, then over SSH to the production Gunicorn/FastAPI listener on
`25051-api`. Health reported `database: true` against VM2's running PostgreSQL
16. The temporary Nginx listener used the lab proxy configuration with its
listen and upstream addresses adjusted for the SSH path. The original
Nginx and API services were left in place. No credentials were recorded.

| Check | HTTP status | Observed result |
| --- | --- | --- |
| Preflight logged-out profile | 401 | Pass |
| Registration | 201 | Pass |
| Sign-in | 200 | Pass |
| Authenticated profile (user id, email and role) | 200 | Pass |
| Password change | 200 | Pass |
| Session ended after password change | 401 | Pass |
| Old password rejected | 401 | Pass |
| New password accepted | 200 | Pass |
| Sign-out | 200 | Pass |
| Profile rejected after sign-out | 401 | Pass |

<details>
<summary>Sanitized command output</summary>

```text
{"success":true,"data":{"hostname":"25051-api","ip":"192.168.51.20","database":true},"error":null}
Mac SSH -> VM1 Nginx -> SSH -> VM2 production Gunicorn and PostgreSQL
UTC: 2026-12-12T21:22:50+00:00
Environment: Darwin arm64 Python 3.12.16
Origin: http://127.0.0.1:18801
PASS preflight logged-out profile: HTTP 401
PASS registration: HTTP 201
PASS sign-in: HTTP 200
PASS authenticated profile (user ID, email and role): HTTP 200
PASS password change: HTTP 200
PASS session ended after password change: HTTP 401
PASS old password rejected: HTTP 401
PASS new password accepted: HTTP 200
PASS sign-out: HTTP 200
PASS profile rejected after sign-out: HTTP 401
PASS: 10/10 checks. Disposable account retained in the lab database; no credentials logged.
```

</details>

## Mahad's Windows connectivity verification

Recorded: 2026-12-11T03:11:00.8320600+05:00
Environment: Lenovo Windows laptop
Command: Test-NetConnection 192.168.51.10 -Port 80

- PingSucceeded: True
- Round-trip time: 11 ms
- TcpTestSucceeded: False

## Earlier isolated runtime attempt

The isolated Linux runtime could not reach the host-only VM address.
This earlier run stopped before registration.

```text
UTC: 2026-12-10T21:45:53+00:00
Environment: Linux x86_64 Python 3.13.5
Origin: http://192.168.51.10
PENDING preflight logged-out profile: network request did not complete; 0/10 verified.
```
