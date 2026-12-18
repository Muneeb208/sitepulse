# SitePulse Phase 2 — Deployment verification

[Download the Phase 2 submission report (PDF)](Phase2_Report.pdf).

**Observed 10 December 2026, Asia/Karachi.** Vue 3 and Vite provide the
frontend. Ubuntu VM1 serves the production assets and proxies the relative
API paths. Ubuntu VM2 runs the integrated FastAPI app and PostgreSQL 16.16.

## Addressing and services

| System | Lab address | Lab interface and MAC | Services |
|---|---|---|---|
| Mac | `192.168.51.1/24` | `bridge100`, static alias | Browser and curl |
| `25051-web` | `192.168.51.10/24` | `lab0`, `52:55:55:98:4d:61` | Nginx on port 80 |
| `25051-api` | `192.168.51.20/24` | `lab0`, `52:55:55:c1:64:dc` | Gunicorn/Uvicorn on `192.168.51.20:8000`, PostgreSQL on `127.0.0.1:5432` |

The two guests have static lab addresses with no lab gateway. Each separate
NAT interface has its own default route through `192.168.5.2`. The macOS
vmnet bridge also retained its platform-assigned `192.168.18.1` address.
The Mac used the `192.168.51.1` alias for the lab requests.

## Observed results

- The VMs pinged each other with zero packet loss. VM1 resolved
  `api.lab.local` to `192.168.51.20` through its hosts file. The addresses,
  routes, neighbors, MACs, and listeners are shown in the
  [network capture](captured-network.jpg) and [command output](final-lab.txt).
- In the Mac browser at `http://192.168.51.10`, sign-in succeeded. The demo
  account submitted a [three-field form](deployed-form.jpg), and the
  [saved record](deployed-record.jpg) appeared after a full reload. Signing
  out returned the browser to the sign-in page. The Mac smoke test also
  checked the production assets, SPA refresh routes, and logged-out HTTP 401.
- [Health](deployed-health.jpg) through VM1 returned HTTP 200 with VM2's
  hostname and `database: true`. [Whoami](deployed-whoami.jpg) returned the
  Nginx TCP peer `192.168.51.10`. The [backend log capture](captured-proxy.jpg)
  shows that peer alongside the original Mac address `192.168.51.1` from
  `X-Real-IP`.
- VM2 was rebooted. Its boot ID changed and both PostgreSQL and the production
  API started automatically. The [reboot output](captured-reboot.jpg) shows
  that the health request through VM1 again reported `database: true`.
  PostgreSQL 17 on the Mac remained reachable.

The direct-run app and API images are live browser captures. Demo values are
fictional.

The report also includes the original [macOS Terminal capture of the 10 December
network, proxy and reboot output](mac-terminal-network-reboot.png) and
[macOS Terminal capture of the 13 December PKT authentication
output](mac-terminal-auth.png). Both Terminal captures display saved test output.
The [website record](mac-chrome-websites.jpg) and [health
response](mac-chrome-health.jpg) were captured in Chrome on the Mac on
13 December PKT using the temporary SSH-forwarded route.

## Live VM retest, 18 December 2026

The [web VM Terminal capture](vm-web-terminal-18-dec.png) shows name
resolution, the ping to the API VM, the Nginx listener and a proxied health
response with `database: true`. The [API VM Terminal
capture](vm-api-terminal-18-dec.png) shows the reverse ping and the active
Gunicorn and PostgreSQL listeners. Both pings reported zero packet loss.

## Member 2 authentication verification

Mahad's script and Windows connectivity observations were merged through
[PR #7](https://github.com/Muneeb208/sitepulse/pull/7). On 13 December, all ten
auth checks passed from Muneeb's Mac through temporary SSH forwarding to
Nginx on VM1 and the running API and PostgreSQL on VM2. The same-day direct
host-only attempt stopped before registration because the Mac bridge was
down. [Commands and actual results](mahad-auth-verification.md).

## Networking questions

1. The subnet is `192.168.51.0/24`, with broadcast `192.168.51.255` and 254
   usable IPv4 addresses. Destinations in that subnet match the more specific
   directly connected route through `lab0`, so VM1 resolves the peer's MAC
   using ARP. Other destinations use the NAT default gateway if no more
   specific route applies.
2. VM1's NSS order is `files dns`. It checks `/etc/hosts` first, then the
   configured DNS resolver. A DNS server could supply the mapping when the
   hosts entry is absent, or the lookup order would need to change for DNS to
   take precedence over an existing hosts entry.
3. `127.0.0.1` accepts local loopback connections. `0.0.0.0` listens on all
   IPv4 interfaces. Binding to `192.168.51.20` limits the API listener to
   VM2's lab address. PostgreSQL uses loopback because only the API on VM2
   needs database access.
4. Nginx terminates the browser connection and opens a separate connection
   from VM1 to VM2. VM2 therefore sees VM1 as its peer. Nginx forwards the
   original client address in `X-Real-IP`, which the API logs separately.
5. The Vue frontend uses relative `/api/` URLs. The browser sends those
   requests to the same VM1 origin that serves its assets. Nginx forwards
   the API traffic to VM2, which keeps the frontend and API under one
   browser origin.
