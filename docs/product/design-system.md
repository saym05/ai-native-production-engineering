# Turaq design system

Tokens live in `frontend/src/styles.css`. Added in the redesign for issue #96.

## Direction
An honest ledger: warm paper, one pine accent, tabular figures. The money is the subject, so the signature element is the cost composition bar (rent, utilities, deposit, commission), with a hatched segment when utilities are unknown.

## Colour
| Role | Token | Value |
|---|---|---|
| Page | `--bg` | `#f7f5f0` |
| Surface | `--card` | `#fffdf9` |
| Sunken | `--sunken` | `#efece4` |
| Text | `--text` | `#17201c` |
| Muted text | `--muted` | `#55625c` |
| Accent | `--accent` / `--accent-strong` | `#17563f` / `#0f3f2d` |
| Warning | `--warn-bg` / `--warn-text` | `#fbefd3` / `#6b3b0c` |
| Error | `--error` | `#a82316` |
| Cost parts | `--part-*` | pine, sage, ochre, brick |

Colour never carries meaning alone: every cost part is also a labelled row, and unknown utilities have a text note.

## Type
Geist variable, self-hosted (SIL OFL 1.1, licence next to the font). It covers Cyrillic and the Kazakh letters; it lacks the tenge sign, and the app writes `KZT`. Headings are 620 to 700 with negative tracking. Figures are tabular.

## Shape and depth
Radii: 6 px inside controls, 10 px controls, 18 px surfaces. Two shadows, `--shadow` and `--shadow-lift`, tinted with the text colour. Touch targets are at least 44 px.

## Components
Header with a menu below 920 px, search panel (advanced filters collapse below 600 px), listing card with one stretched link, cost breakdown with bar, sticky cost panel on the listing page, booking table that stacks below 640 px, empty, error, notice and skeleton states.

## Pictures
Listings have no photo field, so pictures are original vector drawings (`frontend/src/components/Art.tsx`), tagged "Illustration" and explained in the footer. They are never presented as the flat.

## Motion
CSS only, no animation library. Entrance rise (520 ms), card lift and picture zoom on hover, press scale on buttons, menu and notice drop-in, cost bar growth, and section settling on scroll where `animation-timeline` is supported. Text moves but does not fade. `prefers-reduced-motion` turns everything off.
