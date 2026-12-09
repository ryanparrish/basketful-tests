# Issue #164 — Participant app hammers program-config/current/ after session expiry: 181×429 in 10s

Issue: https://github.com/ryanparrish/basketful_app/issues/164
Investigation date: Dec 9, 2026. Code under test: `origin/main` @ `aaf3dad`
(Nov 26, 2026), worktree of the real participant-frontend, vitest + jsdom.

## Symptom (production logs, app="basketful")

Dec 9, 2026, 04:46 UTC: one Windows/Chrome client received 181×429 on
`GET /api/v1/settings/program-config/current/`. Per-second counts from
04:46:24Z ramp 1, 8, 22, 10, 8, 17, 20, 14 — a sustained ~8–22/s, not a
single synchronized spike. The same client had spent the prior 11 minutes
in a normal authenticated ordering session (~100 calls: balances,
validate-cart, my-window, products; all 200s), and the burst window mixes
in an auth refresh, five 401s, and a logout. The night before, a different
client produced 24×429 in 5s on the same endpoint.

Server context: DRF throttles are per client IP (`core/throttling.py`,
`core/settings.py`): anon 20/min, user 100/min across all endpoints. A 429
on program-config means the IP had already burned its 100/min budget.

## Hypotheses and what the tests showed

`repro-429.test.ts` runs against the app's real QueryClient defaults
(App.tsx: staleTime 5 min, retry 1) and the real `secureClient` interceptor;
only the network transport is stubbed (custom axios adapter).

- **H1 — the ValidationContext poll storms on its own. ELIMINATED.**
  The programConfig query (staleTime 5 min, refetchInterval 60 s) under a
  permanent 429 produced **2 fetches in the first 10 seconds and 20 in 10
  virtual minutes** (one fetch + one retry per poll tick). Two orders of
  magnitude below the observed burst.
- **H2 — the 401 interceptor multiplies requests when the refresh token is
  expired. ELIMINATED.** 30 concurrent program-config requests, refresh
  answering 401 `token_expired`: exactly **30 data requests** (no
  multiplication), **1 refresh attempt** (the `isRefreshing` flag serializes
  correctly), **1 session-expired event**. Every caller settles.
- **H3 — the login-page mount fetch amplifies. ELIMINATED.** LoginPage's
  effect performs exactly one fetch per mount with no loop or retry;
  181 requests in 10 s would require 18 mounts/second, and no code path
  remounts automatically at any rate (the session-expired dialog navigates
  only on a user click).

All 3 tests pass.

## Conclusion

**The burst rate cannot be reproduced from any single-tab code path in the
shipped participant app.** Every in-app mechanism that touches this
endpoint is bounded and now test-proven bounded. The remaining candidates
sit outside a single tab:

1. Many concurrent contexts sharing one per-IP throttle identity (the log
   "client" and the DRF bucket are both per-IP): many tabs, or several
   participants behind one pantry/library NAT, with aligned activity.
   Even this needs an implausible tab count at the tested per-tab rates,
   unless a context was remounting far faster than the tested paths.
2. A request repeater on the participant's machine outside the app code
   (browser extension, stuck tooling) replaying the config request.

The fixes proposed in #164 (respect 429 with backoff, dedupe the poll,
cache the reCAPTCHA key fetch) are still worth doing — they cut the noise
floor and stop the app from adding retries to a tripped limiter — but they
should not be expected to fully explain or eliminate this burst until the
actual repeating context is identified. If it recurs, capture the burst
client's full request mix at second resolution: a pure program-config
stream points outside the app; a boot-sequence mix points at remounting
contexts.

## Run it

Copy `repro-429.test.ts` into `participant-frontend/src/shared/api/__tests__/`
on `origin/main` and run:

```text
npx vitest run src/shared/api/__tests__/repro-429.test.ts
```

Observed Dec 9, 2026: 3 passed. Console lines:
`[H1] program-config fetches: first 10s = 2, 10 min total = 20` and
`[H2] settled=30 programConfigRequests=30 refreshAttempts=1 sessionExpiredEvents=1`.
