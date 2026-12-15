# UI evidence (issue #47)

Captured on 2026-12-15, after the client changes (#126), from the real app: production build served by `vite preview`, the FastAPI
backend and PostgreSQL 17 on one Windows 11 developer machine, Playwright 1.66.0 Chromium.
External APIs were disabled, so "nearby places" shows its unavailable state.

**All listings and people on these screens are demo data**, created by `frontend/e2e/seed.ts`; the
banner and the titles say so. The photographs are licensed stock images, not of any listed flat.
The PNG files are reduced to 256 colours to keep the repository small. Russian and Kazakh text still needs native-speaker review.

## Accessibility result

`axe-results.json`, written by `frontend/e2e/a11y.spec.ts` (axe-core through
`@axe-core/playwright` 4.14.1; tags wcag2a, wcag2aa, wcag21a, wcag21aa, wcag22aa):

- 102 scans: 17 page states x RU, KK, EN x desktop (1280 px) and mobile (375 px);
- 0 violations of any impact, so 0 serious or critical;
- 12 results marked "incomplete", all `color-contrast`: axe could
  not measure text against its background there. They have not been checked by hand.

States scanned: search results, empty search, failed search, listing (signed out and renter),
missing listing, log in, register, bookings (renter and lister), viewing (renter and lister),
forgot password, reset password, alerts, new listing, manage listing with the edit form open. Also tested: keyboard-only search and navigation, language persistence, and no sideways
scrolling at 320 px.

Automated checks cover only part of WCAG. No manual screen-reader test and no usability test with
people has been done.

## Screenshots

`<screen>-<desktop|tablet|mobile>-<ru|kk|en>.png`. The search page is captured at three sizes in
three languages; other screens at desktop and mobile in one language each.

Regenerate (empty database, API running):
`CAPTURE_UI=1 VITE_DEMO_DATA=1 npx playwright test screenshots`
