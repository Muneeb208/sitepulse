# Local evidence run — 7 December 2026

All observations below were performed on Muneeb's Mac against the merged
phase1/backend implementation, using PostgreSQL 16.16 and real HTTP requests.
No second-device result is claimed.

## Completed

- Regression suite: **79 passed, no skips, 1 existing library deprecation warning**
  in 5.44 seconds, using `python -m backend.tests.run_postgres`.
- **42 checked curl requests** passed: 34 against the primary API on port 8000
  and 8 supplementary `curl -v` checks against an owned temporary instance of
  the same integrated app on loopback port 8001.
- Real status codes: 200, 201, 400, 401, 403, 404 and a controlled database-error 500.
- Registration/duplicates, valid/invalid login, cookie flags, normal/admin roles,
  ownership, website CRUD, monitoring and stored history.
- Bcrypt database hash and Fernet phone ciphertext compared to the API's dummy
  phone output for the same website ID.
- Verified JWT header/claims and 1200-second lifetime; forged and expired JWTs
  rejected; password change revoked a previously valid token; old password
  rejected, new password accepted, logout cleared its cookie.
- Actual database health true/false/true and API recovery, by stopping/restarting
  only the dedicated project PG16 cluster on port 55416. PostgreSQL 17 was retained.
- Actual API/database loopback TCP connections and real local socket cases 1/3
  with established connections. A same-Mac LAN-address refusal was explicitly
  labelled supplemental, not a partner-laptop test 2.
- Actual Uvicorn access logs were captured from the temporary port-8001 evidence
  instance; all seven required HTTP status codes are represented. That instance
  was stopped afterward. The original primary API on 8000 was retained.

## Delivered evidence

Archive supplied in the chat: **SitePulse-local-evidence-2026-12-07.zip**.
It contains 59 genuine browser screenshots: 4 direct Swagger response captures
and 55 browser views of the corresponding saved live test output. The latter
are labelled as captured transcripts, not live Swagger interactions or Terminal
window screenshots. Terminal UI capture was unavailable. JSON was formatted for
readability; password/cookie values and non-demo email addresses were redacted.

Also included: raw sanitized output files, a request manifest, screenshot index,
SHA-256 checksums, and a summary with the networking question explanations.
JPEG files were reopened and verified; the ZIP integrity check passed. A scan
found no configured secrets, demo passwords or complete JWTs in the evidence.

Only new dummy accounts/data were used for the live auth/CRUD workflow. The dummy
websites were deleted through their owner API as part of the DELETE/404 tests.
Local account credentials and cookie jars remain in ignored, private .local
files and are excluded from the evidence archive and Git.

## Still pending

1. Genuine second-device socket tests 2/4, remote whoami and external DB refusal.
2. Final PostgreSQL 16 port-5432 evidence. This Mac's PG16 uses provisional 55416
   to preserve its existing PG17 on 5432.
3. TA approval and an accurate topology label for any VPN/VM/phone substitute
   for the specified same-Wi-Fi/hotspot demonstration.

The user currently has only one Mac available. No VM, VPN or remote-device test
was performed, and none was substituted with a second terminal on the same Mac.
