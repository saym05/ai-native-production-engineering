# Turaq design system

Tokens live in `frontend/src/styles.css`. Earlier directions: issues #96 and #99. Current direction: issue #105.

## Direction
Rooms first, the monthly total plainly beside them. A warm greige ground holds rounded ivory and walnut panels in an asymmetric grid with narrow equal gutters. The reference is a furniture studio site the team chose; its composition and mood are followed, its brand and content are not.

## Colour
| Role | Token | Value |
|---|---|---|
| Page | `--bg` | `#ebe6de` |
| Panel | `--card` | `#f8f5f0` |
| Sunken | `--sunken` | `#e8e1d7` |
| Text | `--text` | `#1e1a17` |
| Muted text | `--muted` | `#5f5249` |
| Walnut panels | `--walnut` | `#35251b` |
| Accent | `--accent` / `--accent-strong` | `#4a3224` / `#2c1d14` |
| Round arrows | `--taupe` | `#84705f` |
| Warning | `--warn-bg` / `--warn-text` | `#f3e3c3` / `#5c3508` |
| Cost parts | `--part-*` | walnut, taupe, brass, terracotta |

Colour never carries meaning alone: every cost part is also a labelled row, and unknown utilities have a text note.

## Type
Geist variable, self-hosted (SIL OFL 1.1). It covers the Kazakh letters and lacks the tenge sign, so the app writes `KZT`. Display headings are weight 200 to 300; body text and labels are 400 or heavier. The home word is sized from its panel (`cqi`), so the Russian and Kazakh words fit too. Figures are tabular.

## Shape
Radii 6, 10 and 18 px; buttons are pills. A round arrow marks a way further and is decorative: the link or card around it carries the name. Touch targets are at least 44 px.

## Pictures
Licensed Unsplash photographs, self-hosted (`frontend/src/assets/photos/CREDITS.md`). A warm grade is applied in CSS; the files are unchanged. Each is tagged "Illustrative photo", and the gallery and footer say they do not show the flat.

## Components
Header with a menu below 960 px, home hero with one large word, search bar divided by hairlines, a lead listing across the row with four under it on the home page (flats come before the explainer panels on phones), listing card with one link, cost breakdown with bar, district tiles, sample ledger, dark "how it works" panel, promise columns, lister panel, photo mosaic (a swipe strip below 900 px) with a full-screen viewer, walnut AI concierge panel, sticky booking bar below 860 px.

## Motion
CSS only. One authored moment: the home hero opens and its word rises. Other pages settle on change. Photographs open as they are scrolled to, where `animation-timeline` is supported; boxes that hold words are never clipped. Hover moves only for fine pointers. `prefers-reduced-motion` turns everything off.

## Considered and rejected
Suggestions from the design skills that were not taken: glassmorphism and a teal palette, a serif display face, GSAP or another motion library, film grain, nested double borders, uppercase labels above headings.
