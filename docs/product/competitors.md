# Competitor Teardown

- Date of research: 2026-12-11 (all access dates below are 2026-12-11)
- Issue: #8; unit economics and store rating counts added on 2026-12-12 under #45
- This comparison used public pages. A [separate archive study](validation/pain-mining.md) followed on 16 December.
- Method: public pages only, fetched by an AI agent with a web-fetch tool. No paid scraping service, no login, no purchase. Page text was read through an automated summarizer, so short quotes are reproduced as the page text reported to us; anyone citing them in the defense should re-open the URL.
- Rule: anything we could not verify is written as "Unknown". Absence in what we saw is not proof that a feature does not exist.

## Competitors chosen

1. **krisha.kz**: Kazakhstan real estate classifieds (sale and rent), operated by Kolesa AO per its App Store listing.
2. **OLX.kz, Real estate section**: general classifieds with a long-term apartment rental category.
3. **Airbnb monthly stays in Almaty**: furnished stays of 28 nights or more, booked and paid online.

## Summary table

| | krisha.kz | OLX.kz (real estate) | Airbnb monthly stays (Almaty) |
|---|---|---|---|
| Pricing for listers | Free posting within a limit; over the limit, posting is paid. Paid promotion: packages, "Горячие", "ТОП", "Срочно торг" (90 units, 1 unit = 1 KZT). Other service prices are "not fixed" per help center [K1][K2]. App in-app purchases: "Plus" subscription 3,350 KZT and 4,200 KZT, business "Plus" 4,200 KZT, balance top-ups 999 KZT and 1,690 KZT [K3] | Unknown. App Store page lists no in-app purchases [O1]; help center did not load for automated fetch [O4] | Host fee: most hosts pay a 15.5% single fee, or 3% under the split-fee model [A1] |
| Pricing for renters | Unknown; no renter fee found in the pages we read | Unknown; no renter fee found in the pages we read | Guest service fee 14.1% to 16.5% of subtotal under split fee [A1]. First month charged up front, later months charged 10 days in advance [A2] |
| Onboarding friction (lister) | Identity verification article exists in help center [K1]; App Store says free posting [K3]. Whether verification is required for all rental listings: Unknown. Help center says a rental with a fixed start date is posted "за 14 дней" (14 days ahead) [K1] | Unknown | Unknown (host onboarding not researched) |
| Onboarding friction (renter) | Unknown (search pages returned HTTP 468 to automated fetch [K4]) | Search works without login (category page loaded without sign-in [O2][O3]) | Unknown |
| Retention hooks | Search subscriptions ("подписка на поиск"), price analytics, valuation tool, map view [K3] | Favorites and notifications about similar items and price drops; in-app chat [O1] | Unknown for renters; long-term cancellation policy needs about 30 days notice [A2] |
| What they do not show (in what we saw) | Unknown for total monthly cost: listing pages blocked automated fetch [K4]. Regulations reviewed do not mention commission, utilities or deposit for ordinary listings [K2] | Long-term rental search: no filter for commission, utilities or deposit; first 8 search cards show title, price, location, date only [O3]. Listing detail pages not opened | Monthly price not shown on the Almaty monthly page we loaded; 4 listings shown without price [A3] |
| Long-term viewing booking | Online booking is for daily rentals in Astana, Almaty and Karaganda; connection free, 15% commission on completed bookings [K5]. For long-term rentals or viewings: not mentioned in that article | Not seen | Not applicable (instant booking of the stay itself, no viewing) |
| Unit economics (company level, see below) | Krisha alone: Unknown. Kolesa Group (cars and real estate), H1 2023, as reported: revenue about 27 billion KZT, net income about 6 billion KZT [K6] | Unknown | Global FY2025: revenue 12.2 billion USD, gross booking value 91.3 billion USD, net income 2.5 billion USD [A4]. Almaty or long stays alone: Unknown |
| Gap for us (hypothesis) | Total monthly cost and long-term viewing slots, if interviews confirm the pain | Same; OLX already does price-drop alerts, so alerts are not our gap | Serves short furnished stays; a 12-month unfurnished lease for a student is a different product. Price level in Almaty: Unknown |

## Unit economics detail (added 2026-12-12)

| Measure | krisha.kz (Kolesa Group) | OLX.kz | Airbnb (global) |
|---|---|---|---|
| Revenue | About 27 billion KZT (about 60 million USD), H1 2023, group level [K6] | Unknown | 12.2 billion USD, FY2025 [A4] |
| Profit | Net income about 6 billion KZT, H1 2023 [K6] | Unknown | Net income 2.5 billion USD; adjusted EBITDA 4.3 billion USD (35% margin); free cash flow 4.6 billion USD, FY2025 [A4] |
| Volume | Unknown | See market size below | 533.0 million nights and seats booked, FY2025 [A4] |
| Take rate | Not a booking model; per-listing revenue Unknown | Unknown | 13.4% for FY2025, our division of revenue by gross booking value [A4] |
| Valuation signal | Kaspi.kz agreed in 2023 to buy 40% for 88.5 million USD [K6] | Price of the Verny Capital purchase: Unknown [O5] | Not used |
| CAC, ARPU per lister, churn | Unknown | Unknown | Unknown |

None of these figures describes the economics of long-term rentals in Almaty, and none is a benchmark for our ARPU.

## App Store rating counts by storefront (2026-12-12)

From Apple's iTunes Search API [I1]. These are counts of ratings, not of users or complaints.

| App | `kz` store | `ru` store |
|---|---|---|
| Krisha.kz | 10,897 | Not queried |
| OLX.kz | 32,284 | About 6.2 thousand (2026-12-11, [O1]) |
| Airbnb | 1,572 | Not queried |

## Conflicting or uncertain facts (recorded, not resolved)

| Topic | Source A | Source B |
|---|---|---|
| krisha.kz listing lifetime | Help center summary: listing active 14 days [K1] | Regulations section 6: listing placed for one week, then archived [K2] |
| krisha.kz registration | App Store: posting is free [K3]; a search snippet said "без регистрации" (not verified on the page) | Help center has an identity verification article [K1] |
| krisha.kz regulations document | URL is on krisha.kz [K2] | Text refers to "Kolesa" as the operator; consistent with App Store developer Kolesa AO [K3] |
| OLX.kz ownership | App Store developer: Grupa OLX [O1] | Kapital.kz (page dated 06.11.2026) reports Verny Capital, through Beeline Kazakhstan, acquired 100% of OLX Kazakhstan from OLX Group [O5] |

## Market size facts (as reported, not verified by us)

- OLX Kazakhstan: "about 9 million monthly active users" and "more than 52% of the active internet audience", as reported by Kapital.kz [O5]. These are the article's figures, not ours.
- krisha.kz App Store rating 4.6 from about 11 thousand ratings [K3]; OLX.kz App Store (ru store) rating 3.8 from about 6.2 thousand ratings [O1]. Ratings are not user counts.

## Sources

| ID | URL | Accessed | What we used |
|---|---|---|---|
| K1 | https://krisha.kz/content/articles/2024/2024-spravochnyy-centr | 2026-12-11 | Help center: paid services list, "Срочно торг" price, identity verification article, 14-day rules |
| K2 | https://krisha.kz/content/special/info/regulations | 2026-12-11 | Regulations: limits, paid over-limit posting (1.17.1), one-week placement (6), agent rules (3.4.1) |
| K3 | https://apps.apple.com/kz/app/krisha-kz-%D0%B2%D1%81%D1%8F-%D0%BD%D0%B5%D0%B4%D0%B2%D0%B8%D0%B6%D0%B8%D0%BC%D0%BE%D1%81%D1%82%D1%8C/id965180355 | 2026-12-11 | App Store: developer, rating, in-app purchase prices, feature list |
| K4 | https://krisha.kz/arenda/kvartiry/almaty/ | 2026-12-11 | Returned HTTP 468 to automated fetch; nothing verified |
| K5 | https://krisha.kz/content/articles/2025/2025-onlayn-bronirovanie-kak-sdat-kvartiru-posutochno | 2026-12-11 | Daily-rental online booking: "Подключение к сервису бесплатное", commission 15% of rent on successful bookings; no mention of long-term rentals |
| O1 | https://apps.apple.com/ru/app/olx-kz-%D0%B2%D0%B0%D0%BA%D0%B0%D0%BD%D1%81%D0%B8%D0%B8-%D0%BD%D0%B5%D0%B4%D0%B2%D0%B8%D0%B6%D0%B8%D0%BC%D0%BE%D1%81%D1%82%D1%8C/id663699492 | 2026-12-11 | App Store: developer, rating, chat, favorites, price-drop notifications |
| O2 | https://www.olx.kz/d/nedvizhimost/kvartiry/ | 2026-12-11 | Real estate category, subcategory URLs |
| O3 | https://www.olx.kz/nedvizhimost/arenda-kvartiry/ | 2026-12-11 | Long-term rental filter labels; first 8 cards; "more than 1 000 listings" (all of Kazakhstan) |
| O4 | https://help.olx.kz/ | 2026-12-11 | Did not render for automated fetch; nothing verified |
| O5 | https://kapital.kz/business/155246/vernyj-kapital-sovmestno-s-beeline-kazahstan-zavershili-sdelku-po-priobreteniyu-olx-kazahstan.html | 2026-12-11 | Ownership change and audience figures, as reported |
| A1 | https://www.airbnb.com/help/article/1857 | 2026-12-11 | Host and guest service fee percentages |
| A2 | https://www.airbnb.com/help/article/245 | 2026-12-11 | Payment schedule for 28+ nights; long-term cancellation policy |
| A3 | https://www.airbnb.com/almaty-kazakhstan/stays/monthly | 2026-12-11 | Almaty monthly stays page; no prices shown to us |
| A4 | https://s26.q4cdn.com/656283129/files/doc_financials/2025/q4/Airbnb_Q4-2025-Shareholder-Letter-Final.pdf | 2026-12-12 | FY2025 revenue, gross booking value, nights and seats, profit |
| K6 | https://www.onlinemarketplaces.com/articles/leading-classifieds-group-in-kazakhstan-kolesa-taken-over-by-fintech-and-e-commerce-firm-kaspi-kz/ (article dated 2023-08-03) | 2026-12-12 | Press report of the Kaspi.kz deal and Kolesa Group H1 2023 figures; not checked against Kaspi's filings |
| I1 | https://itunes.apple.com/search (entity=software, country=kz) | 2026-12-12 | Rating counts; itunes.apple.com/robots.txt disallows `/search*` to crawlers |

## Could not verify (open items)

- krisha.kz: what a rental listing card and detail page show (utilities, deposit, commission fields). Needs a manual check by a team member in a normal browser, with screenshots committed.
- krisha.kz: current prices for packages, "Горячие" and "ТОП".
- OLX.kz: listing fees and limits for real estate; what a listing detail page shows.
- Airbnb: monthly prices in Almaty; host onboarding steps in Kazakhstan.
- Kaspi.kz Объявления was considered as a fourth competitor; its help page lists questions about paid listing cost and limits but showed no answers to automated fetch (https://guide.kaspi.kz/client/ru/advertisement/conditions, accessed 2026-12-11).
