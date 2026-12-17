# Turaq: product summary

Part 1 of the rubric, 30%. State on 2026-12-17. Not part of the 7 minute talk.

Turaq is long-term rentals in Kazakhstan with the full monthly cost in KZT, in seven cities. It is Track B, row 12 (Airbnb), narrowed to long-term rentals. The product is built and was public at turaq.com.kz when checked on 17 December. At 18:43 Almaty time, operators had verified 19 external participants. No day-seven cohort had matured.

## The problem we assume

| Figure | Formula | Why it matters |
|---|---|---|
| Monthly total | rent + utilities | Unknown utilities are flagged and never counted as zero |
| Move-in cost | monthly total + deposit + commission | The cash needed on the first day |

Hypothesis: students and newcomers cannot compare flats, because utilities, deposit and commission come up on the phone or at the viewing. In the interviews, 6 of 10 student renters described costs they learned late: provisional support, not proof.

![Demo listing cards with monthly total and move-in cost](assets/screens/demo-search-cards.png)
*Real app running locally, invented listings, captured 2026-12-15 after the client changes.*

## Core complexity of the reference product

| Track B row 12 asks for | In Turaq | State |
|---|---|---|
| Geospatial search | Distance filter in SQL. Map search from 0.5 to 10 km | Map live, PR #189 open |
| No double booking | One confirmed booking per viewing slot, enforced by a unique index | Built |
| Help deciding (beyond row 12) | AI rental advisor on a listing, through OpenAI; off until a key is set | Built, never run against the real API |
| Dynamic pricing | Suggested rent from similar listings, adjusted by viewing requests in the last 14 days and days on market, capped at 10% each way. A stated rule, not a fitted model; no automatic repricing | Built |
| Escrow and review state machine | Viewing lifecycle (completed, no-show, cancelled), two-sided reviews, deposit escrow as a sandbox: no money moves | Built as a sandbox |

## Competitors, read on 2026-12-11

| | krisha.kz | OLX.kz | Airbnb monthly stays |
|---|---|---|---|
| Lister pays | Free within a limit, then paid posting and promotion | Not established | Guest fee 14.1 to 16.5% under split fee |
| Renter friction | Unknown: search pages returned HTTP 468 | Search works without login | Unknown |
| Retention hook | Search subscriptions, price analytics, map | Favorites, price-drop notices, chat | Unknown for long stays |
| Total monthly cost | Unknown | No filter for commission, utilities or deposit | Short furnished stays, a different product |

Full table with sources and company figures: `docs/product/competitors.md`.

## gstack reviews before code

Four reviews (office-hours, CEO, design, engineering) were run by an AI agent, with no founder answering live. What they cut or changed:

| Change | Reason recorded |
|---|---|
| Headline moved from price alerts to total monthly cost | OLX already sends price-drop notices |
| Cut payments and escrow, in-app chat, dynamic pricing, Astana, importing other sites' listings | Scope for one team and a short deadline. The cities came back on 2026-12-15 after client feedback (#119). Sandbox escrow and dynamic pricing came back later because Track B requires them |
| Cut a separate search service and a message broker | PostgreSQL and an outbox table are enough for V1 |
| Kazakh interface deferred in design review | Added later under issue #47; strings not reviewed by a native speaker |

## Kill criteria, set before any interview

| Hypothesis | Continue if | Stop or pivot if |
|---|---|---|
| H1 renters are surprised by total cost | 5 of 10 renters | 2 or fewer |
| H2 commission and deposit strain budgets | 4 of 10 renters | 1 or fewer |
| H3 arranging viewings wastes time | 5 of 10 renters | 2 or fewer |
| H4 listers will enter cost data | 3 of 5 listers | 0 or 1 |
| H5 people commit to something | 5 of 15 interviewees | 1 or fewer |

Provisional result on the team's 15 interview records (`docs/product/cusdev-synthesis.md`): H1 and H3 reach their continue thresholds on the renter records, H2 and H4 are open, H5 is met only provisionally.

## Validation results against the course targets

| Requirement | Target | Achieved | What exists |
|---|---|---|---|
| Mom Test interviews | 15 | **15 records** | 11 met the original two-city criteria. All 15 fit the expanded geography. |
| AI-era demand or payment proofs | 3 | Argument, reviews, commitments | 158 archived complaints, 3 within two years. No paid conversion. |
| Weekly partners | 3 | **3 commitments** | Initial feedback received. Next round pending. |
| External users | 20 | **19 verified** | 3 had a booking or alert. D7 pending. |
| Feedback-to-ship cycles under 24 h | 3 | Timing incomplete | Two reviewers requested map search. The public site now offers it. |

## Why a chat prompt is not a substitute

A chat model can add the numbers. It cannot hold today's listings, search them by total cost, lock a viewing slot that two renters want, or send a price alert next week. This argues that Turaq is not a wrapper. It says nothing about demand.

## Unit economics (a model, not a measurement)

| ₸ per month | 1K users | 10K | 100K |
|---|---|---|---|
| Infrastructure | 125,562 | 153,064 | 769,050 |
| Cost per active user | 126 | 15 | 8 |
| Gross margin at an assumed ARPU of 150 | 16% | 90% | 95% |
| CAC payback, months, at an assumed CAC of 600 | 24.6 | 4.5 | 4.2 |

Published inputs: Yandex Cloud Kazakhstan prices and the National Bank rate. Assumed: 3,000 ₸ per paying lister, 5% of active users pay, the cluster size at each tier. With 1% paying, 1K users lose money. Model: `docs/product/unit-economics.md`.

## Growth

| Item | State |
|---|---|
| Growth loop | Built: share a listing's monthly cost, tagged links, no login to view |
| Funnel | 145 visits, 21 sign-up events, 22 detail views and 4 bookings counted by tab session. See `docs/product/pilot-2026-12-17.md`. |

## Next steps that need people

1. Interview four more listers in Almaty or Astana to close H4, and follow up the open H2 answers.
2. Offer the concierge pilot to 5 renters and record what they do with the cost summary.
3. Recruit one more external user with consent. Recheck the roster and wait for a complete day-seven cohort.
