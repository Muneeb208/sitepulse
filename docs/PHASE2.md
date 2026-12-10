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

## Enable VM2 and observe the proxy

Install Python 3.12 and PostgreSQL 16 on `25051-api`. Put the checkout in
`/opt/sitepulse`, create the `sitepulse` Linux service account and virtual
environment there, and install `deploy/phase2/requirements-api.txt`. The
service account needs read and execute access to the checkout and its virtual
environment. Store `DATABASE_URL`, `JWT_SECRET`, `FERNET_KEY`,
`SERVER_HOSTNAME=25051-api`, `SERVER_IP=192.168.51.20` and `COOKIE_SECURE=false`
in a root-readable `/etc/sitepulse/api.env`. Initialize the schema with
`python -m backend.init_db` under the same service environment.

Use a dedicated app role and database. For an app role named `sitepulse`
with a database named `sitepulse`, put its rules above the general rules
in `pg_hba.conf`:

```text
local all sitepulse reject
host sitepulse sitepulse 127.0.0.1/32 scram-sha-256
host all sitepulse 0.0.0.0/0 reject
host all sitepulse ::/0 reject
```

Use `listen_addresses = 'localhost'` and port 5432. Install the
[systemd unit](../deploy/phase2/sitepulse-api.service) in
`/etc/systemd/system/`. Run `sudo systemctl daemon-reload`, then
`sudo systemctl enable --now postgresql sitepulse-api` after the lab interface
is configured. Gunicorn starts Uvicorn workers on `192.168.51.20:8000`.
Forwarded IP interpretation is disabled so `whoami` reports the real TCP peer.

From the Mac, request `http://192.168.51.10/api/v1/whoami`. On VM2, run
`sudo journalctl -u sitepulse-api -n 25 --no-pager`. The deployment wrapper
records a separate `x_real_ip` only for `whoami` received from the designated
VM1 peer. With the prescribed topology, expect
`tcp_peer=192.168.51.10 x_real_ip=192.168.51.1`. This observation does not
change authentication or the JSON response.

After a controlled reboot of VM2, confirm the expected names, bindings and
`systemctl is-active postgresql@16-main sitepulse-api`, and rerun the Mac
smoke check through VM1. Collect the actual screenshot evidence after these
checks complete.

### Staged VM checkpoint

On 10 December, both Ubuntu 24.04 arm64 guests booted with their assigned
hostnames. The web guest passed `nginx -t`, resolved `api.lab.local` to
`192.168.51.20` via its hosts file, and returned the real Vue entry point
with HTTP 200 on a local request to `/websites`. Both guests passed
`netplan generate`.

The API guest initialized the real PostgreSQL 16.16 schema on loopback
port 5432. A temporary Gunicorn/Uvicorn listener on the API guest's
loopback interface returned `database: true`. A forwarded-IP header did
not alter the observed TCP peer. After rebooting the guests, Nginx and
PostgreSQL restarted automatically. The production Gunicorn unit is
enabled and needs the static lab interface for its bind address.

The host-only network still needs to be started on the Mac. The guest-local
checks do not establish cross-VM reachability, production API recovery,
or the through-Nginx client IP result.

### Live guest network and recovery

On 10 December both guests used their assigned static `lab0` addresses,
with the default route on the separate NAT interface. They pinged each
other with zero packet loss. VM1 resolved `api.lab.local` through its hosts
file and the production Nginx smoke test passed from VM1 through to VM2.
Gunicorn listened on `192.168.51.20:8000` and PostgreSQL on
`127.0.0.1:5432`. VM2's boot ID changed during the reboot check and
both services came back automatically. Health through VM1 again reported
`database: true`.

The successful proxy log in this run reports `.10` for both addresses
because the request originated on VM1. The macOS host bridge initialized at
`192.168.18.1`; the host-side `192.168.51.1/24` alias and the browser
demonstration remained pending at this checkpoint.
[Observed output](../reports/phase2/guest-lab-verification.txt).

### Final deployment verification

The Mac-to-VM deployment passed on 10 December. See the [Phase 2 report and evidence](../reports/phase2/README.md) for the browser, proxy peer, and reboot checks.
