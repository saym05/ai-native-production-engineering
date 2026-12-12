# Design, UX and accessibility skills used for the UI (issue #47)

Date: 2026-12-12. Only skills that were actually invoked are listed. Skill output was treated as
advice: `design-review.md` and the repository rules won every conflict.

## 1. ui-ux-pro-max

- Name: `ui-ux-pro-max:ui-ux-pro-max`
- Source: Claude Code plugin `ui-ux-pro-max-skill`, version 2.15.0
- Asked: a visual system (palette, type, spacing) for a rental web app with no hero, no webfonts
  and hand-written CSS, plus UX rules for forms, empty, loading and error states. Ran its
  `search.py` with `--design-system`, two `ux` queries and one `color` query.
- Changed:
  - adopted the "trust teal" primary `#0F766E` on slate neutrals;
  - empty states offer an action, errors offer "Try again" and are announced (`role="alert"`);
  - a rejected form field is marked `aria-invalid` and focused; labels are always visible;
  - skeletons replace bare "Loading..." on search, detail, bookings and alerts.
- Rejected: the suggested "Hero-Centric" pattern and glassmorphism (ruled out by
  `design-review.md`), and the Cinzel / Josefin Sans pairing (the CSP allows no external fonts).
- Evidence: `frontend/src/styles.css`, `frontend/src/components/states.tsx`,
  `docs/evidence/ui/search-desktop-en.png`, `docs/evidence/ui/search-empty-mobile-ru.png`

## 2. ux-ui-agent-skills: a11y-audit

- Name: `ux-ui-agent-skills:a11y-audit`
- Source: Claude Code plugin `ux-ui-agent-skills`, version 3.1.0 (local marketplace)
- Asked: audit the Turaq React UI (search, cards, cost breakdown, slots, forms, header) and give
  the fixes to apply during the redesign. Followed its WCAG 2.2 checklist
  (`accessibility/wcag-checklist.md`) and measured colour pairs with its `scripts/contrast.py`.
- Changed: 44 px targets, unique page titles (2.4.2), focus moved to `main` after navigation,
  `lang` on the page and on each language button (3.1.1, 3.1.2), status messages in live regions
  (4.1.3), and a reflow check at 320 px, which found the bookings table scrolling sideways; the
  table now stacks on narrow screens.
- Not run: the skill's `measure_render.mjs` and `verify_states.mjs` gates (they take a static HTML
  file, not this single-page app). Rendered checks were done with axe in Playwright instead.
- Contrast measured with `contrast.py` (WCAG ratio, foreground on background):

  | Pair | Ratio |
  |---|---|
  | text `#0f172a` on page `#f8fafc` | 17.06 |
  | muted `#475569` on card `#ffffff` | 7.58 |
  | accent `#0f766e` and white, either way | 5.47 |
  | active nav `#115e59` on `#ccfbf1` | 6.73 |
  | error `#b91c1c` on `#fef2f2` | 5.91 |
  | success `#166534` on `#f0fdf4` | 6.81 |
  | warning `#78350f` on `#fef3c7` | 8.15 |
  | control border `#64748b` on `#ffffff` | 4.76 |

- Evidence: `docs/evidence/ui/axe-results.json`, `frontend/e2e/a11y.spec.ts`

## 3. ux-ui-agent-skills: ux-writing

- Name: `ux-ui-agent-skills:ux-writing`
- Source: the same plugin, version 3.1.0; used `content/voice-tone.md` and
  `accessibility/i18n-rtl.md`
- Asked: review and write microcopy in English, Russian and Kazakh for empty states, errors,
  buttons and booking and alert confirmations.
- Changed: errors say what happened and what to do, raw API text is never shown, empty states name
  the first action, "Cancel" became "Cancel viewing", full sentences with named placeholders and
  `Intl.PluralRules` replace string concatenation for counts, dates use `Intl`.
- Known gap: the archive confirmation uses the browser dialog, so its buttons cannot restate the
  action as the skill recommends.
- Evidence: `frontend/src/i18n/messages.ts`, `docs/evidence/ui/search-empty-mobile-ru.png`
