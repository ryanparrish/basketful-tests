# Issue #163 — Program pause Resync 404s in production

> **CORRECTION (Dec 7, 2026): the conclusion below was wrong.** The tests in
> this folder ran against a local clone a week behind origin/main. Commit
> 0625520 (Nov 26, 2026, PR #159 for #141) deliberately REMOVED the resync
> endpoint and the frontend Resync button and retired the stored voucher
> pause flag in favor of the live multiplier. Production's backend is
> current; its 404 is correct behavior. The actual defect is version skew:
> the deployed staff frontend is pre-refactor, so it still shows the button
> and still reads the retired stored flag for the Vouchers display. Fix:
> deploy the current staff frontend image. Issue #163 was closed as not
> planned with a correction comment. The original text is kept below as the
> record of the investigation, superseded by this note.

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
