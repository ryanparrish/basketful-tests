# basketful-tests

Reproduction and regression tests from Basketful issue investigations.

Each folder belongs to one GitHub issue in
[ryanparrish/basketful_app](https://github.com/ryanparrish/basketful_app)
and holds the test written to prove (or eliminate) the suspected cause,
plus a short note on what the test showed.

These tests run inside the `basketful_app` codebase (they import its
components and test setup). This repo is the evidence record, not a
standalone runnable suite.

## Folders

- `issue-133-mobile-cart/` — participant on a phone has no way to open
  the cart. Tracker row: Tuesday Spanish / Nayade Zubiarre, 2026-11-10.
  Issue: https://github.com/ryanparrish/basketful_app/issues/133

- `issue-163-resync-404/` — staff Resync on a program pause 404s in
  production while sibling actions work; tests prove the endpoint is fine
  on main, so the deployed backend build diverges from main. Tracker row:
  Internal, 2026-12-07. Issue:
  https://github.com/ryanparrish/basketful_app/issues/163

- `issue-164-429-loop/` — a participant client received 181×429 on
  program-config/current/ in ~10s; tests against the real client code
  eliminate the poll, the 401 interceptor, and the login mount fetch as
  single-tab causes, so the burst's repeating context sits outside one
  tab. Issue:
  https://github.com/ryanparrish/basketful_app/issues/164
