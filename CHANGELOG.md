# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Public map search (2026-12-17)

Two [reviewers](https://github.com/saym05/ai-native-production-engineering/blob/ad598f2ec43180e5b34bfbd1a3ecc89e3a4d0f13/docs/product/validation/design-partners.md) asked to choose an area on a map. Renters on [the public site](https://turaq.com.kz/) can now select a point and search within 0.5–10 km. [PR #189](https://github.com/saym05/ai-native-production-engineering/pull/189) was open at review. The original feedback timestamp and the reply to reviewers are missing, so the elapsed time remains unverified.

## Client changes (2026-12-15, #118 to #125)
- Seven cities and 70 invented demo listings (`python -m app.demo_seed`); districts depend on the city.
- City photographs on the search page, more varied interior photographs, one quiet demo notice.
- Password recovery by e-mail; a reset ends earlier sessions. New tables and settings, see `.env.example`.
- The advisor can also be asked about the listings a search found. Off without a key.
- Plainer homepage wording in three languages, one icon set, a winter hat behind `VITE_HOLIDAY`.
- These came from the client, not from outside users.

## Motion (2026-12-15, #107)
- Page transitions, a photograph that travels from card to listing, cards that move when search results change, scroll arrivals, gallery, menu, loading and concierge states. Movement is off under reduced motion. See `docs/product/motion.md`.
- No new dependency, API or database changes.
- Fixed: the listing card covered the home headline between 820 and 1060 px (#115); the header menu was transparent between 961 and 1100 px (#116).

## Warm architectural redesign (2026-12-14, #105)
- New direction for the web app: warm ivory and walnut panels, a photographic home hero, hairline search bar, photo cards, a dark concierge panel and light display type. See `docs/product/design-system.md`.
- Home page shows one lead listing with four under it (three on phones). The worked cost example comes before them, after them on phones.
- District tiles no longer show a listing count: it was taken from the first page of results only.
- No API or database changes.

## Rental advisor (2026-12-14, #100)
- An AI advisor on the listing page, answering from the listing's figures through the OpenAI API. Off until the operator sets `TURAQ_OPENAI_API_KEY`. See `docs/adr/0005-rental-advisor.md`.
- New: `GET /api/v1/advisor`, `POST /api/v1/listings/{listing_id}/advisor`.

## Web redesign with photography (2026-12-14, #99)
- Licensed photographs, a photo gallery with a full-screen viewer, a new home page, search, cards and listing page, and a new mark. Photographs are labelled as illustrative: they do not show the listed flats.
- Page-change and scroll motion in CSS, off under reduced motion.
- No API or database changes.

## Web redesign (2026-12-14, #96)
- New design system, home page, catalogue cards, listing layout, mobile menu and motion. See `docs/product/design-system.md`.
- Listing pictures are original illustrations and are labelled as such.
- No API or database changes.

## [Unreleased]

### Added

- Viewing lifecycle (completed, no-show, cancelled), two-sided reviews, a sandbox deposit escrow (no money moves) and a price insight from comparable listings (#77).
- Russian, Kazakh and English interface, redesigned screens, listing edit and archive, alerts page, automated accessibility checks.
- Sharing a listing's monthly cost, and an anonymous first-party funnel (aggregate counters only).
- PgBouncer, daily database backups with a restore drill, log export to Loki, alert rules, a read-only on-call helper and a chaos drill.
- Terraform for the target cloud setup (validated, never applied), secret rotation script, cost estimate.
- Windows start, stop, check and test scripts.

### Changed

- Notifications are delivered by a separate worker process (`python -m app.worker`) with retry backoff, no longer by the API (#48).
- Cancelling a viewing that is already cancelled or has started now returns 409. `GET /me/bookings` also lists viewings on the caller's own listings.

### Fixed

- A null value in a listing update returned 500.
- Removing the utilities amount sent a false price-drop alert.
- A viewing slot of an archived listing could be booked.
- Out-of-memory restarts from password hashing, and geo search loading every row.
