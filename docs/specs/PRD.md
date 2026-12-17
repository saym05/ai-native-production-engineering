# PRD: Turaq

Version 0.2, 2026-12-12. Issues #11, #77. Status: draft built on hypotheses. Each pain below is marked with its evidence status and is updated from `docs/product/cusdev-synthesis.md` as interviews come in.

## Problem (hypothesis)

Students and newcomers renting long term in Almaty and Astana compare listings whose advertised price leaves out utilities, deposit and agent commission. Arranging viewings takes many messages, and the same flat is often already taken. The [16 December synthesis](../product/cusdev-synthesis.md) provisionally supports cost surprise (6/10 renter records) and search friction (7/10). The team confirmed 11 interviews under the original criteria and 15 under the expanded scope on 17 December.

**Research follow-up #148.** F1 and F3/F7 already existed. Keep both totals separate and test whether renters can identify unknown charges (R-03, R-04) and cancel a viewing before travel (R-08). Proposed additions include seasonal estimates (R-10) and explicit deposit refund terms (R-06, R-09). No rollout or measured impact is claimed.

Coverage, changed on 2026-12-15 after client feedback (#119): the catalogue now takes seven cities (Almaty, Astana, Shymkent, Karaganda, Aktobe, Pavlodar, Kaskelen). The original hypothesis concerns Almaty and Astana. From 17 December 2026 the [follow-up screener](../product/cusdev-script.md) covers all seven cities. Check whether the same cost and viewing problems occur across the wider market and report the original sample separately.

## Users

| Persona | Job to be done |
|---|---|
| Renter (student, newcomer) | Find a flat whose real monthly cost fits the budget, near the university or work, and see it in person soon |
| Lister (landlord, agent) | Fill viewing times without back-and-forth chat and stop showing the flat to people who cannot afford it |

## Features in scope (V1)

| ID | Feature | Traces to pain (status) |
|---|---|---|
| F1 | Full monthly cost in KZT: rent + utilities (or flagged unknown), and move-in cost (first month + deposit + commission) | H1 provisional |
| F2 | Search by city, district, budget on the monthly total, rooms, and distance from a point | Hidden costs, location (hypothesis) |
| F3 | Viewing slots that two renters cannot book at the same time | H3 provisional |
| F4 | Price-drop alerts via Telegram when the monthly total falls | Missing good offers (hypothesis) |
| F5 | Nearby places (universities, transit, groceries, pharmacies) from OpenStreetMap | Location (hypothesis) |
| F6 | Accounts with renter and lister roles | Needed by F3, F4 |
| F7 | Viewing lifecycle: the lister marks a viewing completed or no-show after its start; either side cancels before it | H3 provisional |
| F8 | Two-sided reviews of a completed viewing (rating 1-5 and short text), hidden until both are in or 14 days pass | Trust (hypothesis; added for course row 12) |
| F9 | Deposit escrow as a SANDBOX record: no money moves, no payment provider, stated on every screen and response | Deposit disputes (hypothesis; added for course row 12) |
| F10 | Price insight: median, percentile and typical rent range from comparable active listings, or "not enough data" below 5 | Hidden costs (hypothesis; added for course row 12) |
| F11 | Listing price history: changes to the full monthly cost in KZT, oldest first (#35) | Hidden costs (hypothesis) |

### F11: Listing price history (#35)

As a renter, I want to see whether a listing's full monthly cost went up or down before I book a viewing.

In scope: public `GET /api/v1/listings/{id}/price-history` with the same visibility as `GET /api/v1/listings/{id}`. Return the listing's existing `PriceChange` rows ordered by `changed_at`, oldest first, with `old_total_kzt`, `new_total_kzt` and `changed_at`. Return an empty list if the monthly total has never changed and 404 if the listing does not exist.

Out of scope for #35: a price history chart, changes to how price changes are recorded, and changes to price-drop alerts (F4).

### F2: Budget range validation (#151)

As a renter, I want to know when my minimum monthly budget exceeds my maximum so I can correct the search, and I want to search for an exact monthly total.

In scope: `GET /api/v1/listings` returns 422 when both bounds are supplied and `min_total > max_total`. Equal bounds are valid and match only listings with that monthly total in KZT.

Out of scope: changes to one-sided budget filters, monthly cost calculations or other search filters.

## Out of scope (cut, see docs/product/*-review.md)

Real payments and real escrow (F9 only records states), an arbiter for disputes, public reviews or ratings on listings, machine-learned or automatically applied prices, in-app chat, scraping other listing sites, native mobile apps. Russian, Kazakh and English interface text was added on 2026-12-12; the Russian and Kazakh strings still need native-speaker review (docs/product/localisation.md).

## Success metrics (to measure, not yet measured)

Activation: a renter books a viewing slot. Lister activation: a listing gets its first booking. Day-7 retention of renters with an active alert.

## Acceptance criteria

See `ACCEPTANCE.md`.

### Listing area validation (#153)

A lister may omit `area_m2`. When provided as a number, it must be greater than zero and at most 2,000 m². Fractional areas are valid.

For otherwise valid `POST /api/v1/listings` requests, regression tests cover rejection of −1, 0 and 2001 with HTTP 422 and acceptance of 1 and 2000. The existing validation rule is unchanged.
