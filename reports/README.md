# Phase 1 report

[Read the PDF report](Phase1_Report.pdf).

Prepared on **9 December 2026 (Asia/Karachi)** from the recorded **7 December
local evidence run**. This preparation/upload date does not change the dates of
the original implementation commits or test observations.

The report covers both members' contributions, implementation and API/security
contracts, the recorded 79 passing automated tests and 42 checked live curl
requests, selected real evidence screenshots, local socket tests and networking
question explanations.

On **9 December 2026**, the Mac and an Ubuntu VM on its private virtual
network passed TCP cases 2 and 4, remote whoami, and external rejection of
database connections. The guest ran PostgreSQL 16.16 on loopback port 5432.
Health reported true, false and true during a controlled guest database
outage. The Mac's PostgreSQL 17 kept the same PID and accepted connections
before, during and after the outage.

The phase brief specifies a physical two-laptop Wi-Fi/hotspot demonstration.
Acceptance of the virtual LAN as a substitute remains for the instructor to
confirm.

Screenshot provenance: four captures in the local archive are direct Swagger
responses; the others show the matching saved actual test output in a browser.
The selected PDF figures retain those distinctions. Secrets, credentials,
cookie values and complete JWTs are excluded.

Fresh direct Swagger checks on **9 December 2026**: health 200/database=true,
logged-out profile 401, and whoami 200/local. Figures 1, 4 and 7 use these
real captures from the running app on this Mac. Full captures, readable crops
and checksums are in [screenshots](screenshots/). Other figures retain their
7 December captured-output provenance. The automated suite was not rerun
for this screenshot update.

[Virtual LAN evidence](screenshots/virtual-lan/) includes a direct Swagger
screenshot for remote whoami and browser captures of the saved socket and
database command output. The combined transcript includes both test timestamps.
The Mac account name was redacted before publication.
