# Fake-Door Pricing Page: Plan

- Issue: #9 (plan). Launch needs its own labelled Issue.
- Requirement: 1.4, method 2 (smoke test with real friction)
- Status on 2026-12-11: **Plan only. No page is live, no visitors, no results.**

## Goal

Measure whether listers (landlords and agents) and renters take a high-intent action when shown a price, not just whether they leave an email.

## Page structure

1. One headline in Russian and English describing the value we are testing (hypothesis): "See the full monthly cost in KZT before you go to a viewing."
2. Two audience blocks with prices.
3. One primary button per tier. Pressing it opens a step that asks for real effort (see below), then shows an honest message: "We are not live yet. We recorded your request and will contact you within 24 hours." No payment is taken.

## Tiers shown (test prices, not decided pricing)

| Audience | Tier | Test price shown | Button |
|---|---|---|---|
| Renter | Free search | 0 KZT | "Start searching" |
| Renter | Concierge check of up to 5 listings | TODO: set before launch, write the value here and in the launch Issue | "Reserve a check" |
| Lister | One listing with verified cost fields and viewing slots | TODO: set before launch | "Reserve a listing slot" |
| Agency | Up to 20 listings | TODO: set before launch | "Book a 15-minute onboarding call" |

Prices are set before launch and not changed during the test window. Do not invent a price from competitor data without citing it; krisha.kz package prices are not fixed per its help center (see `competitors.md`, issue #8).

## Events

| Event | Counts as | Notes |
|---|---|---|
| page_view | Traffic (denominator) | With UTM source |
| tier_click | Low intent | Not reported as demand |
| email_submit | Low intent | Not reported as demand |
| **reserve_submit** (renter concierge or lister slot) | **High intent** | Requires: phone or Telegram handle, city, and for listers the district and monthly rent of a real flat |
| **call_booked** (agency) | **High intent** | A real calendar slot chosen and attended. Count attended calls separately |
| deposit_paid | Highest intent | Out of scope unless a payment flow is approved in a separate Issue; no money is collected in this plan |

Only reserve_submit and call_booked are reported as demand. Each is followed up by a human within 24 hours.

## Thresholds (set before launch)

Fill in before launch and commit before the first visitor:

| Metric | Continue if | Kill or rethink if |
|---|---|---|
| reserve_submit / unique visitors (renters) | TODO | TODO |
| reserve_submit (listers), absolute count | TODO | TODO |
| call_booked (agencies), absolute count | TODO | TODO |

## Traffic sources

UTM-tagged links in channels where target users are, for example public rental chats in Telegram (respecting chat rules) and university notice boards. No paid ads unless a budget is approved in a separate Issue (requirement 1.4 method 5).

## Ethics

- The page states clearly after the click that the service is not live yet.
- No payment details are collected.
- Contact data is used only to follow up on this request and deleted after the course if the person does not join the pilot.

## Results

| Date range | Visitors | tier_click | reserve_submit | call_booked | Notes |
|---|---|---|---|---|---|
| | | | | | |
