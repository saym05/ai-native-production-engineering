# Design Review: Turaq (working name)

- Skill applied: gstack `gstack-plan-design-review`, frontmatter `version: 2.0.0`, gstack suite `VERSION` 1.61.0.0
- Skill file: `~/.claude/skills/gstack-plan-design-review/SKILL.md` (Step 0 "Design Scope Assessment", Design Principles, UX Principles) and `~/.claude/skills/gstack-plan-design-review/sections/review-sections.md` (Passes 1 to 7)
- Date: 2026-12-11
- Issue: #8
- Review target: the V1 scope in `ceo-review.md` (there is no UI or DESIGN.md yet)

## How the review was run

The skill starts with a hard scope gate (AskUserQuestion: what to review) and asks one question per issue. It was applied by the AI agent, non-interactively. The gate was answered by assumption: "B) a plan", namely the V1 scope in `ceo-review.md`. The gstack designer binary was not used, so no mockups were generated; this review is text and ASCII only. All user behavior below is a hypothesis until interviews and usability sessions happen.

## Step 0A. Initial rating

Design completeness of the plan: 2/10. The plan says what the system does (cost fields, slots, alerts) but not what the renter sees first, what an empty search shows, or how the booking conflict looks. A 10 would specify the search result card, the cost breakdown, the booking flow with every state, and mobile layout, because most first searches are likely on a phone (hypothesis).

## Pass 1: Information architecture

Question raised: what does the renter see first, second, third on a result card?

Decision (constraint worship, "only 3 things"):

```
+-----------------------------------------------+
| 1. Total per month:  245 000 KZT              |  <- largest text
|    Move-in cash:     640 000 KZT              |
| 2. 1-room, 38 m2, Almalinsky district, map pin|
| 3. [ Book a viewing ]  next slot: Sat 14:00   |
|    rent 200 000 + utilities ~45 000 (estimate)|  <- breakdown, smaller
+-----------------------------------------------+
```

Numbers above are layout placeholders, not market data.

## Pass 2: Interaction state coverage

| Feature | Loading | Empty | Error | Success | Partial |
|---|---|---|---|---|---|
| Search | Skeleton cards | "No flats under 200 000 KZT in this area. Widen the area or raise the budget" with both controls | "Search failed, retry" keeps filters | Cards sorted by total monthly cost | Listings with "utilities estimate" are labelled as estimate |
| Cost breakdown | Inline | Not possible: publishing requires all fields | n/a | Rent, utilities, deposit, commission, total | Utilities "estimate" shows a range label |
| Book viewing | Button spinner, disabled | "No open slots. Get a Telegram message when the lister adds slots" | "This slot was just taken" plus next 3 slots | Confirmation with address, time, lister contact, cancel link | Telegram not linked: confirmation stays on a page with its own link, plus a prompt to connect Telegram |
| Lister: add listing | Save spinner | First-run checklist | Field-level messages in Russian and English | Preview of the renter card | Draft saved |

## Pass 3: User journey

| Step | Renter does | Feels (hypothesis) | Plan specifies |
|---|---|---|---|
| 1 | Opens link from a friend or Telegram | Doubt: "another listing site" | The first screen shows totals, not a sign-up wall |
| 2 | Sets budget as total per month | Relief if totals fit | Budget filter applies to total, not rent |
| 3 | Opens a listing | Checks for hidden costs | Breakdown visible without scrolling on mobile |
| 4 | Books a slot | Anxiety about whether it is real | Instant confirmation and lister name |
| 5 | Goes to viewing | Wants reminders | Telegram reminder (V1 if time allows, else manual) |

## Pass 4: AI slop risk

Rejected patterns: hero section with stock photo, 3-column feature grid, "Find your dream home" copy, carousel. The search page is the landing page.

## Pass 5: Design system

No DESIGN.md exists. Recommendation from the skill: run a design consultation before frontend work. Recorded as a TODO for the frontend issue, not done here.

## Pass 6: Responsive and accessibility

- Mobile first: single column cards, sticky "Book a viewing" button, touch targets at least 44 px.
- Map: list view is the default on mobile; map is one tap away. The map must not be the only way to search (keyboard and screen-reader users).
- Currency always written as "KZT" with thin-space thousands separators; never mixed with USD.
- Languages: Russian first, English second (hypothesis about the audience; Kazakh deferred, see cuts).

## Pass 7: Unresolved design decisions

| Decision needed | If deferred |
|---|---|
| How to show utilities when the lister only knows "about 30 to 50 thousand" | Engineers will store one number and the estimate looks exact |
| Whether the renter must log in to book | Either spam bookings or a sign-up wall before value |
| What a no-show does to the renter and lister | Listers stop trusting bookings |

## What we cut or changed

1. Changed: budget filter uses total monthly cost, not rent.
2. Changed: listing cannot be published without all four cost fields; "included" and "estimate" are explicit options. This adds lister friction on purpose; interviews must confirm listers accept it (see `kill-criteria.md`).
3. Cut: landing page separate from search; the search page is the entry point.
4. Cut: in-app chat; the booking confirmation shows the lister's chosen contact.
5. Cut for V1: Kazakh language UI (Russian and English only). Deferred, not dropped.
6. Cut: photo galleries beyond 10 images, virtual tours.
7. Changed: map is secondary on mobile; list is default.
