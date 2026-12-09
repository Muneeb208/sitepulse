# Phase 1 report

[Read the PDF report](Phase1_Report.pdf).

Prepared on **9 December 2026 (Asia/Karachi)** from the recorded **7 December
local evidence run**. This preparation/upload date does not change the dates of
the original implementation commits or test observations.

The report covers both members' contributions, implementation and API/security
contracts, the recorded 79 passing automated tests and 42 checked live curl
requests, selected real evidence screenshots, local socket tests and networking
question explanations.

Outstanding items are explicitly marked: genuine second-device cases 2/4,
remote whoami, external database refusal and final PostgreSQL 16 port-5432
evidence. No substitute topology or unperformed test is presented as passed.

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
