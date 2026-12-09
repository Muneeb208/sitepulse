# Phase 2 integration

The brief fixes Vue 3, Vite, Vue Router and plain fetch. The browser uses
relative `/api/v1/…` URLs in both environments. Vite forwards local requests
to `127.0.0.1:8000`. On VM1 the Nginx site serves the static build and forwards
`/api/` to `api.lab.local:8000`. The API owns the HTTP-only cookie and whoami
observes the TCP peer. Keep `COOKIE_SECURE=false` on Phase 2 HTTP.

## Run locally

With the Phase 1 database running, start the integrated API from its configured
checkout:

```sh
.venv/bin/python -m uvicorn backend.app.team_app:app --host 127.0.0.1 --port 8000 --no-proxy-headers
```

From this checkout, run `npm ci --prefix frontend`, then
`npm run dev --prefix frontend` and open `http://127.0.0.1:5173`.
Use the same browser hostname throughout so the cookie stays on its origin.
Create a demo account, sign in, and save a website using a name, a public
HTTP(S) URL and optionally a phone. Refresh the list and verify the record is
still there. Changing the password ends the session. The new password should
work on the next sign-in. Build with `npm run build --prefix frontend`.

## Lab addressing

Roll 25051 is the lower roll number. Reserve `192.168.51.0/24` for the host-only
network, with DHCP disabled. Capture actual interface names and MAC addresses
from the guests after creating them.

| Machine | Lab IPv4 | Role |
| --- | --- | --- |
| Mac host | 192.168.51.1/24 | Browser and curl |
| 25051-web | 192.168.51.10/24 | Nginx and static Vue files |
| 25051-api | 192.168.51.20/24 | FastAPI and PostgreSQL 16 |

Each Ubuntu Server VM has a NAT adapter for package downloads plus the
host-only adapter with its static netplan address and no lab gateway. On VM1
add `192.168.51.20 api.lab.local` to `/etc/hosts`. Copy
`frontend/dist/` to VM1's `/var/www/app/` using SCP and install
`deploy/phase2/nginx-lab.conf` as its enabled site in place of the default
site. Run `sudo nginx -t` before reloading. Verify an SPA route after
refresh and run `curl http://192.168.51.10/api/v1/health`.

VM2 should run gunicorn with Uvicorn workers under systemd on
`192.168.51.20:8000`. Use a local PostgreSQL 16 connection over TCP to
`127.0.0.1:5432` with SCRAM for the app user. Keep credentials in the backend
environment and verify the trusted TCP peer and `X-Real-IP` separately in
the proxy demonstration. Coordinate ownership of VM2 and the proxy evidence
with Mahad before changing his modules.

Final evidence still requires both VMs, the static addresses and routes,
bidirectional connectivity, name resolution, listening services, integrated
browser usage, proxy client IP evidence and a reboot recovery check.

## Verified on the Mac

On 9 December 2026 the production build passed and Vite forwarded API
requests to the existing Phase 1 backend. The browser signed in, displayed
the user role, saved all three website fields, kept the record after a full
reload, and returned to sign-in when a signed-out user opened the protected
route. The registration and change-password pages rendered in the browser.
Separate HTTP requests through Vite proved registration, password change,
rejection of the old password, sign-in with the new password and logout.

[Local browser evidence](../reports/phase2/local-website-saved.jpg) uses a
disposable account and sample record. The existing Mac PostgreSQL 16
instance on port 55416 supported this local test. The VM2 requirement remains
PostgreSQL 16 on loopback port 5432. These checks are local integration evidence.
