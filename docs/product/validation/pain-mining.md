# Market Pain Mining: Method

- Issue: #9 (method), #45 (collection)
- Requirement: 1.4, method 4 (100+ real user complaints, 1 to 3 star reviews)
- Update on 2026-12-16: [Krisha.kz archive analysis](krisha-findings.md) covers **158 complaints**. Only **3** meet the original 24-month window after deduplication. The archive is a separate exploratory sample. Independent coding and the recent sample remain open.

## Collection attempt, 2026-12-12 (Issue #45)

The plan was to collect 1 to 3 star reviews from Apple's customer-reviews RSS JSON feeds (`https://itunes.apple.com/{country}/rss/customerreviews/...`). It was stopped, and no review was coded.

Why it stopped:

- `https://itunes.apple.com/robots.txt` (read 2026-12-12) contains `Disallow: /*/rss/*`, which covers these feeds.
- Apple's website terms ban robots and page scraping, including getting material by means "not purposely made available through the Site" (https://www.apple.com/legal/internet-services/terms/site.html, read 2026-12-12). We did not settle whether an RSS feed counts as purposely made available. The media services terms page did not load.
- The AI agent's permission check then refused the collector run as unauthorized access. The agent did not try another route to the same data.

What ran before the robots.txt file was read: probe requests to some of these feeds, to see how many reviews they hold. Only counts were printed and no review text or name was written to disk. For example, the `kz` krisha.kz feed returned 100 reviews, 54 of them 1 to 3 stars, dated 2025-11-07 to 2026-12-01 (dates cover all ratings). These are availability counts. They are not coded complaints and do not count toward the 100.

Also checked on 2026-12-12: `https://www.reddit.com/robots.txt` disallows all automated access; `https://play.google.com/robots.txt` disallows `/store/getreviews`. Other sources in this file were not checked for automated access.

App Store ids found through Apple's iTunes Search API, for whoever collects (the same robots.txt disallows `/search*`, so look up any further id by hand):

| App | Id | Scope |
|---|---|---|
| Krisha.kz | 965180355 | Kazakhstan, sale and rent |
| OLX.kz | 663699492 | Kazakhstan, general classifieds; keep housing reviews only |
| Недвижка.kz | 1630108222 | Kazakhstan real estate |
| Kn.kz | 6746929154 | Kazakhstan real estate |
| Циан | 911804296 | Russia, sale and rent |
| Яндекс Аренда | 1638372880 | Russia, long-term rent |
| Яндекс Недвижимость | 1020247568 | Russia, sale and rent |
| Locals | 1003769301 | Russia, rent without agents |
| Airbnb | 401626263 | Track B reference, mostly short stays; not evidence about long-term renting in Almaty |

## Original collection plan (12 December)

A team member decides between these:

1. **Collect by hand** in a browser, as this method already allows. Save `app,country,date,rating,text` (and `code`, your own reading) to `scripts/pain_mining/data/reviews.csv`, which is gitignored. Leave out names and avatars. Then run:

   ```bash
   python scripts/pain_mining/code_reviews.py scripts/pain_mining/data/reviews.csv --collected YYYY-MM-DD --out scripts/pain_mining/coding_table.csv
   ```

   The script applies inclusion rules 1 and 2, removes duplicates by app and text (not by author as rule 4 says, because author data is not collected; texts under 30 characters are never merged), assigns keyword codes, and reports how often they differ from the `code` column. It does not judge rule 3 (topic). Its keyword rules have been run only on made-up test rows, so their error on real reviews is unknown.
2. **Get permission** from Apple, or from another platform, for automated collection.
3. **Use an openly licensed dataset.** One candidate is https://github.com/yandex/geo-reviews-dataset-2023 (MIT, Yandex Maps reviews of organizations in Russia, January to July 2023). It is not about our competitors or Kazakhstan, so it would not by itself satisfy requirement 1.4 as written. It was not downloaded.

## Findings and spec changes

See the [16 December findings](krisha-findings.md) for design implications and limits. The tables below preserve the original protocol. No spec changes have been made.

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
