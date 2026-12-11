# CEO Review: Turaq (working name)

- Skill applied: gstack `gstack-plan-ceo-review`, frontmatter `version: 1.0.0`, gstack suite `VERSION` 1.61.0.0
- Skill file: `~/.claude/skills/gstack-plan-ceo-review/SKILL.md` (Step 0 "Nuclear Scope Challenge", 0A to 0D) and `~/.claude/skills/gstack-plan-ceo-review/sections/review-sections.md` (Section 2 "Error and Rescue Map", Section 4 "Data Flow and Interaction Edge Cases", Required Outputs)
- Date: 2026-12-11
- Issue: #8
- Mode selected: SCOPE REDUCTION ("find the minimum viable version that achieves the core outcome")

## How the review was run

The skill is interactive and asks for approval on every scope change through AskUserQuestion. It was applied by the AI agent, non-interactively. Each approval gate was replaced by an explicit written decision in this file; the team approves or rejects them in the PR review. No customer evidence exists yet. All market statements are hypotheses unless they cite `competitors.md`.

## 0A. Premise challenge

| Question from the skill | Answer now |
|---|---|
| Is this the right problem? | Unknown. Hypothesis, not validated: hidden total cost and viewing coordination are the pains. Interviews (#9) decide |
| What is the actual user outcome? | A renter signs a lease whose total cost matches what they expected, with fewer wasted viewings. Hypothesis |
| What happens if we do nothing? | Renters keep using krisha.kz and OLX plus phone calls. We do not know the cost of that today |

## 0B. Existing leverage

No application code exists in this repository. RentScout is a design reference only (ADR-0001): it contributes the idea of an honest monthly-cost breakdown, not code.

## 0C. Dream state

```
CURRENT STATE                 THIS PLAN (6-day V1)               12-MONTH IDEAL (hypothesis)
Renter browses krisha/OLX ->  Almaty only, listings with     ->   Almaty and Astana, verified listers,
calls each lister for the     structured cost fields, total       reviews after viewings, saved searches,
real cost, books viewings     monthly cost in KZT, viewing        alerts, partner agencies paying for
by phone                      slots without double booking        listings
```

## 0C-bis. Implementation alternatives

| Approach | Summary | Effort | Risk | Completeness |
|---|---|---|---|---|
| A. Minimal viable | Cost-transparent listings, map and budget search, viewing slots with lock, Telegram notification on booking and price change, one city | M | Medium | 6/10 |
| B. Ideal | A plus escrow deposits, reviews, dynamic pricing suggestions, two cities, verified IDs | XL | High | 9/10 |

Recommendation: A. The deadline is 17 December and requirement 1.5 asks for a 7-day walking skeleton with real users. B cannot ship in that window.

## The finding that changed the plan

The original hypothesis listed price-drop alerts via Telegram as a headline feature. Competitor evidence collected on 2026-12-11 weakens that:

- The OLX.kz App Store description says it can notify users about price drops on favorites and similar items.
- The krisha.kz App Store description lists search subscriptions ("подписка на поиск").

So alerts are table stakes. What stays unclaimed in what we could observe:

- Total monthly cost. On OLX long-term rental search, the 8 cards we looked at showed no commission, utilities or deposit, and the filter list has no such filter. For krisha.kz this is unknown, because the listing pages refused automated fetch (HTTP 468).
- Booking a viewing slot for a long-term rental. The krisha.kz app advertises online booking, but its help article on online booking covers daily rentals ("посуточно") only, with a 15% commission on completed bookings (`competitors.md`, K5). We found no evidence of viewing-slot booking for long-term rentals on any of the three competitors. That is absence of evidence, not proof.

Decision: the headline is "total monthly cost in KZT before you go to a viewing". Price-drop alerts are demoted to a secondary feature built on the same Telegram channel used for booking notifications.

## 0D. Scope reduction: ruthless cut

Must ship together (V1, traced to hypotheses that interviews must confirm before the PRD is final):

1. Lister creates a listing with required cost fields: rent, utilities (fixed amount, estimate, or "included"), deposit, commission. Total first-month cash and recurring monthly cost are computed, not typed.
2. Renter searches one city by map area and by total monthly budget.
3. Lister publishes viewing slots; renter books one; a slot cannot be booked twice.
4. Telegram notification to lister and renter on booking, cancellation, and when a saved listing's total cost drops.

Follow-up PRs (not in V1): saved searches, Astana, reviews, lister verification.

## Track B row 12 alignment and documented deviations

Requirement 1.1 row 12 (Airbnb) lists: geospatial search, availability calendar locking with no double bookings, dynamic pricing, and an escrow/review state machine.

| Row 12 element | V1 decision |
|---|---|
| Geospatial search | In scope (map area search) |
| Calendar locking, no double booking | In scope (viewing slots) |
| Escrow/review state machine | Escrow cut. Replaced by a non-monetary viewing state machine: requested, confirmed, completed, reviewed, with cancelled and no-show branches. Documented deviation |
| Dynamic pricing | Cut for listers. Replaced by price history and price-change events that drive alerts. Documented deviation |

## Error and rescue map (Section 2, top items)

| Codepath | What can go wrong | User sees |
|---|---|---|
| Book viewing slot | Two renters book the same slot at once | Second renter sees "slot just taken" and the next free slots |
| Compute total cost | Lister leaves utilities blank | Listing cannot be published; field says what is missing |
| Telegram notify | Telegram API error or user blocked the bot | Booking still succeeds; in-app status shows "not delivered via Telegram" |
| Price-drop event | Lister edits price up then down repeatedly | Alert only when total drops below the last notified value, at most once per day per listing |

## NOT in scope (V1)

- Payments, deposits held by us, escrow, rent collection
- In-app chat (Telegram and phone cover it)
- Astana (deferred until Almaty works)
- Dynamic pricing suggestions for listers
- Lister ID verification and document checks
- Scraping or importing krisha.kz or OLX listings
- Native mobile apps (responsive web only)

## What we cut or changed

1. Changed: headline value moved from price-drop alerts to total monthly cost in KZT, based on competitor evidence.
2. Cut: escrow and payments; replaced by a non-monetary viewing state machine.
3. Cut: dynamic pricing; replaced by price history and price-change events.
4. Cut: in-app chat.
5. Cut: Astana for V1.
6. Cut: importing listings from other sites; supply comes from listers who sign up (concierge onboarding in #9).

## Update 2026-12-12: the row 12 gaps (Issue #77)

The decisions above are kept as written on 2026-12-11. Both deviations recorded there are now partly closed. This was driven by the course requirement, not by customer evidence.

Built:

- Viewing state machine: confirmed to completed, no_show or cancelled. There is no `requested` state: booking a free slot confirms it at once.
- Two-sided reviews after a completed viewing, hidden until both are in or 14 days pass.
- Deposit escrow as a SANDBOX state machine with an append-only log. No money moves and no payment provider is connected.
- Price insight from comparable active listings (median, percentile, typical rent range). Arithmetic only, no model.

Still cut:

- Real payments, holding money, rent collection.
- An arbiter for disputed deposits.
- Public reviews or ratings on listings, and moderation of review text.
- Automatic or demand-based pricing. The lister always sets the price.
- In-app chat, lister ID verification, importing listings from other sites.
