# Issue #163 — Program pause Resync 404s in production

Tracker row: Internal, 2026-12-07 (staff hit it live: Liz, pause #15, a
multiplier-3 "triple" pause).
Issue: https://github.com/ryanparrish/basketful_app/issues/163

## Symptom

Dec 7, 2026, 8:01–8:08 AM ET: six `POST /api/v1/program-pauses/15/resync/`
in production (app="basketful"), all **404** with the generic 159-byte 404
body. Same session: archive, unarchive, list, active, check_overlap on the
same viewset all returned 200. Log search Nov 16 – Dec 7 shows no resync
call ever succeeding.

## What the test showed

`test_resync_endpoint.py` runs inside basketful_app on main: **3 passed.**

- The resync URL resolves to `ProgramPauseViewSet.resync` on main.
- An in-gate multiplier-3 pause returns 200 and stamps `last_resync_at`.
- An out-of-gate pause returns 400 JSON. The view never returns a bare 404
  for an existing pause, and DRF's object 404 is JSON, not the generic page
  production served.

## Conclusion

Production's 404 cannot come from the current code. The deployed backend's
URL table lacks the resync action while its sibling actions work: the
production web container runs a build that diverges from main for this
viewset (same shape as #133's stale production build). Fix is a backend
redeploy from main plus a post-deploy route smoke check; see issue #163.
