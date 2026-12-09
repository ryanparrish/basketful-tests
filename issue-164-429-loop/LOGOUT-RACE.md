# Follow-up: the logout race (reproduced and fixed)

While explaining the burst client's auth trail, a second defect fell out
of the logs — this one is ours.

## What the logs showed

At both bursts (Dec 8 00:54:58Z, Dec 9 04:46:19Z) the same cluster
appears in the same second: `POST /auth/refresh/` → 401 `token_expired`,
`POST /auth/logout/` → 200. The access token was not expired in either
case (60-minute lifetime; the Dec 9 session was 17 minutes old, all
200s, zero refreshes during ordering). The refresh token (7-day
lifetime) had not aged out either. It had been **blacklisted — by the
logout itself**.

## The race

1. The participant clicks Logout. The logout endpoint blacklists the
   refresh token and clears the cookies.
2. The app tree stays mounted until navigation completes, so a poll or
   in-flight request still fires with no session and gets a 401.
3. The `secureClient` interceptor tries to refresh with the
   just-blacklisted token, gets `token_expired`, and dispatches
   `SESSION_EXPIRED` — the app reports its own voluntary logout as a
   session expiry.

## Repro

`logout-race.test.ts` in this folder uses the real interceptor and the
real `endpoints.login`/`logout` with a stubbed transport that models
the server (after logout: data 401s, refresh answers `token_expired`).

Against `origin/main` (`aaf3dad`, unfixed):

```
× a poll that fires after logout must not attempt a refresh or report session-expired
  AssertionError: expected 1 to be +0   (refreshAttempts after logout)
✓ control: a genuinely expired session (no logout) still refreshes and reports
✓ after a fresh login, expiry handling works again
```

Against the fixed code: **3 passed**. Full participant-frontend suite
on the fix branch: **67 passed**, `tsc -b` clean.

## The fix

PR: https://github.com/ryanparrish/basketful_app/pull/165
(branch `fix/164-logout-race`)

An `isLoggingOut` guard in `secureClient`: set from `endpoints.logout`
and `auth.logout` before the logout POST; the interceptor rejects 401s
quietly while it is set (no refresh, no `SESSION_EXPIRED`, including a
refresh already in flight when logout began); cleared on the next
successful login so expiry handling re-arms.

## Scope

This fixes the auth noise at session end. It does not explain the
181×429 program-config stream itself, which the earlier repro in this
folder showed the shipped client code cannot produce.
