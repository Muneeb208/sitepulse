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

## Configure both lab adapters

Set the hypervisor's host-only adapter to `192.168.51.1/24`, disable its DHCP
server, and attach both guests to it in addition to their NAT adapters.
On the Mac, the host-only network must be reachable directly through the
virtual adapter. A route through the Wi-Fi gateway means the lab adapter
is missing. On this Mac, the existing Lima VM uses a different VZ NAT
network. A Lima host-only network requires administrator setup of
[socket_vmnet](https://lima-vm.io/docs/config/network/managed/macos/).

In each VM console, use `ip -br link` and `ip route` to identify the host-only
interface by the virtual NIC's MAC address. Keep the NAT interface's existing
DHCP and default route. Set the hostname with `sudo hostnamectl set-hostname`
and the name in the addressing table. Copy the corresponding
[web](../deploy/phase2/netplan-web.yaml) or [API](../deploy/phase2/netplan-api.yaml)
template to `/etc/netplan/90-sitepulse-lab.yaml` with mode 0600. Replace
`lab0` with the identified interface and keep the lab interface's DHCP off
in any existing netplan definition. Validate with `sudo netplan generate`
and apply with `sudo netplan try` from the console. Check `ip -br addr`
and `ip route` before testing both directions with ping.

## Deploy and check VM1

Build on the Mac and upload to the SSH user of VM1. Replace `your-vm-user`
with the Ubuntu login name.

```sh
npm ci --prefix frontend
npm run build --prefix frontend
web_ssh=your-vm-user@192.168.51.10
ssh "$web_ssh" 'mkdir -p ~/sitepulse-release'
scp -r frontend/dist deploy/phase2/nginx-lab.conf "$web_ssh:sitepulse-release/"
```

On VM1, install the Ubuntu Nginx package, then add
`192.168.51.20 api.lab.local` to `/etc/hosts` after checking for old
entries. Verify `getent ahostsv4 api.lab.local` returns `192.168.51.20`.

```sh
sudo install -d -m 0755 /var/www/app
sudo cp -R ~/sitepulse-release/dist/. /var/www/app/
sudo install -m 0644 ~/sitepulse-release/nginx-lab.conf /etc/nginx/sites-available/lab
# On a fresh lab VM, disable the stock default site if it is enabled.
if [ -L /etc/nginx/sites-enabled/default ]; then sudo unlink /etc/nginx/sites-enabled/default; fi
sudo ln -sfn /etc/nginx/sites-available/lab /etc/nginx/sites-enabled/lab
sudo nginx -t
sudo systemctl enable --now nginx
sudo systemctl reload nginx
```

Once VM2 is serving the integrated API, run `python3 deploy/phase2/smoke.py`
from the Mac checkout. This checks the production assets, SPA refresh,
database health from `25051-api`, the backend's Nginx peer address and the
logged-out response through VM1. Then verify sign-in, saving a record and
refreshing the records list in the browser at `http://192.168.51.10`.
Capture the `X-Real-IP` evidence separately in VM2's backend logs using the
team's proxy logging configuration.

On 9 December, this smoke check passed against a real Nginx 1.30.8 instance
on Mac loopback. The local run used the built Vue assets and the existing
FastAPI/PostgreSQL backend, with the listen address, document root and
upstream adjusted for the Mac. A separate local request sequence confirmed
the HttpOnly cookie passed through Nginx, the saved record was readable while
signed in, and logout returned the profile endpoint to 401. The VM IPs and
reboot behavior are still pending live verification.
