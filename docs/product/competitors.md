# Competitor Teardown

- Date of research: 2026-12-11 (all access dates below are 2026-12-11)
- Issue: #8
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
| Unit economics | Not public | Not public | Not public at city level |
| Gap for us (hypothesis) | Total monthly cost and long-term viewing slots, if interviews confirm the pain | Same; OLX already does price-drop alerts, so alerts are not our gap | Serves short furnished stays; a 12-month unfurnished lease for a student is a different product. Price level in Almaty: Unknown |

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

## Could not verify (open items)

- krisha.kz: what a rental listing card and detail page show (utilities, deposit, commission fields). Needs a manual check by a team member in a normal browser, with screenshots committed.
- krisha.kz: current prices for packages, "Горячие" and "ТОП".
- OLX.kz: listing fees and limits for real estate; what a listing detail page shows.
- Airbnb: monthly prices in Almaty; host onboarding steps in Kazakhstan.
- Kaspi.kz Объявления was considered as a fourth competitor; its help page lists questions about paid listing cost and limits but showed no answers to automated fetch (https://guide.kaspi.kz/client/ru/advertisement/conditions, accessed 2026-12-11).
