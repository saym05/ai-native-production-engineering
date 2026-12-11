# Market Pain Mining: Method

- Issue: #9 (method). Collection needs its own labelled Issue.
- Requirement: 1.4, method 4 (100+ real user complaints, 1 to 3 star reviews)
- Status on 2026-12-11: **Method only. 0 reviews collected.**

## Sources

| Source | Where | Notes |
|---|---|---|
| App Store, krisha.kz app | https://apps.apple.com/kz/app/id965180355 (kz store; also check ru store) | Developer listed as Kolesa AO (see `competitors.md`) |
| App Store, OLX.kz app | https://apps.apple.com/ru/app/id663699492 (ru store; also check kz store) | |
| Google Play, krisha.kz and OLX.kz apps | Search the app on play.google.com; record the exact app page URL in the results table | Package IDs: TODO, copy from the store URL when collecting |
| 2GIS reviews | Company cards for krisha.kz and OLX offices in Almaty and Astana, if they exist | Record the card URL; if no card exists, write "not found" |

Only public reviews. No login-only content, no private chats. No paid scraping service; collection is manual (copy from the store page) or with a free tool that respects the store's terms. If a store's terms forbid automated collection, collect manually.

## Inclusion rules

1. Rating 1, 2 or 3 stars.
2. Written in the last 24 months before the collection date (record the review date).
3. About renting or letting (long-term or daily), or about listings, search, contact with listers, payment for promotion. Reviews only about app crashes are kept but coded "technical".
4. Duplicates (same author, same text) counted once.

## Coding scheme

Each review gets one primary code and optional secondary codes.

| Code | Meaning | Example signal (paraphrase pattern, not a real review) |
|---|---|---|
| COST_HIDDEN | Price in listing differs from real cost; hidden commission, utilities or deposit | "price shown was not the real price" |
| FAKE_LISTING | Bait, fake or already-rented listing | "the flat was already rented" |
| AGENT_POSING | Agent posing as owner | "said owner, turned out agent" |
| CONTACT_FAIL | Lister does not answer or no-show at viewing | |
| PAID_PROMO | Complaints about paying to post or promote | |
| LIMITS_MODERATION | Listing limits, rejected or blocked listings | |
| SEARCH_FILTER | Missing filters, bad map, irrelevant results | |
| NOTIFY | Missing or excessive notifications | |
| TECHNICAL | Crashes, bugs, slow app | |
| OTHER | None of the above; describe in notes | |

Two team members code the first 20 reviews independently, compare, and agree on definitions before coding the rest. Record the agreement rate.

## Results table

| # | Source | App or company | Review URL or store page URL | Review date | Stars | Language | Text (verbatim, max 2 sentences) | Primary code | Secondary codes | Coder |
|---|---|---|---|---|---|---|---|---|---|---|

## Summary (fill after 100+ rows)

| Code | Count | Share of total | Example row numbers |
|---|---|---|---|
| COST_HIDDEN | | | |
| FAKE_LISTING | | | |
| AGENT_POSING | | | |
| CONTACT_FAIL | | | |
| PAID_PROMO | | | |
| LIMITS_MODERATION | | | |
| SEARCH_FILTER | | | |
| NOTIFY | | | |
| TECHNICAL | | | |
| OTHER | | | |

Interpretation rule: the code counts support or weaken hypotheses H1 and H3 in `kill-criteria.md` but do not replace interviews.
