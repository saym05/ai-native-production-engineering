# Design audit of the client changes, 15 December 2026

Tool: the `gstack-design-review` skill, on the site at `localhost:8080` with the 70 invented
listings. Scope: the changes of issues #118 to #125. The reviewer is the same agent that wrote the
code, so this is a self-review. No independent person has looked at it.

## What was looked at

Home, search results, empty result, listing page, log in, register, forgot password, reset password
with a bad link and the 404 page, in Russian, Kazakh and English at 1440 and 390 px wide, and in
Russian at 768 px. Heading words were also checked at seven widths from 320 to 1440 px. The advisor
panel was seen signed out only, with its server flag mocked; no model was called. Bookings, alerts
and the lister pages were outside the scope.

## Fixed

| Finding | Impact | Fix | Checked by |
|---|---|---|---|
| 001: "Восстановление" broke in the middle on the password page at 1440 px, and a Kazakh district heading broke at 320 px | High | smaller heading in the narrow column; smaller district heading under 360 px | `frontend/e2e/layout.spec.ts`, seen failing first |
| 002: on a 320 px screen a listing with unknown utilities scrolled sideways by up to 31 px | High | the "+ utilities" note moves to the next line in one piece; the amount cannot break | `frontend/e2e/layout.spec.ts`, seen failing first |
| 003: links on their own line were about 21 px tall on phones | Medium | padding on touch screens, layout unchanged | stylesheet only, not measured on a real phone |

## Left as they are

| Finding | Impact | Why |
|---|---|---|
| 004: the Russian budget label wraps and lifts one field of the filter bar | Polish | a shorter label I tried read badly; needs a native speaker |
| 005: two listings in one result list can show the same stock photograph | Medium | 70 invented listings share a few dozen licensed pictures. Choosing per list would give a card and its own page different covers |
| 006: the city links on the home photograph wrap to two rows | Polish | a wider row would put white text over the bright part of the photograph |
| 007: the 404 page offers only a link back to search | Polish | nothing else to offer on that page |

## Test runs

After the fixes the browser suite passed 14 of 14 on a fresh database with a local mail catcher.
An earlier run failed 2 of 14 because of the local setup: a reused database matched one test's
field lookup, and the test API had no mail server.

A screen recording of the fixed site, desktop and phone, with demo listings and no console errors,
is kept with the submission files and not in git. It does not show registration or booking; those
are covered by the browser tests.

## Grades

The reviewer's judgement, not a measurement. Design score B before the fixes, A- after. AI slop
score A-: photographs and type carry the pages, with no gradient decoration, icon circles or
filler copy. The three-step "How it works" row is the closest to a stock pattern.

## Parts of the skill not run

- The outside voices: Codex is not installed and no separate reviewing agent was started.
- The design mockup generator and the annotated screenshots of the skill's own browser. Pages were
  captured with Playwright.
