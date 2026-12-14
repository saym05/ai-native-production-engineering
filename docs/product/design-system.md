# Turaq design system

Tokens live in `frontend/src/styles.css`. First redesign: issue #96. Current direction: issue #99.

## Direction
The photograph sells the place, the ledger tells the price. White gallery surfaces, ink type and one accent. The money is the subject, so the signature element is the cost composition bar (rent, utilities, deposit, commission), with a hatched segment when utilities are unknown.

## Colour
| Role | Token | Value |
|---|---|---|
| Page and card | `--bg`, `--card` | `#ffffff` |
| Sunken | `--sunken` | `#f3f4f6` |
| Text | `--text` | `#12161c` |
| Muted text | `--muted` | `#545d69` |
| Accent (Almaty's Aport apple red) | `--accent` / `--accent-strong` | `#a3232f` / `#821b25` |
| Warning | `--warn-bg` / `--warn-text` | `#fdf1d6` / `#6b3b0c` |
| Error | `--error` | `#b00020` |
| Cost parts | `--part-*` | ink, slate, ochre, apple red |

Colour never carries meaning alone: every cost part is also a labelled row, and unknown utilities have a text note.

## Type
Geist variable, self-hosted (SIL OFL 1.1, licence next to the font). It lacks the tenge sign, and the app writes `KZT`. Headings are 620 to 650 with negative tracking. Figures are tabular.

## Shape and depth
Radii 8, 12, 20 and 28 px; buttons are pills. Listing cards have no box: the photograph is the card. Touch targets are at least 44 px.

## Pictures
Listings have no photo field, so the pictures are licensed Unsplash photographs, self-hosted (`frontend/src/assets/photos/CREDITS.md`). Each is tagged "Illustrative photo", and the gallery and footer say they do not show the flat. `frontend/src/photos.ts` picks them from the listing id.

## Components
Header with a menu below 920 px, search panel docked under the home photograph, listing card with one link, cost breakdown with bar, photo mosaic (a swipe strip below 900 px) with a full-screen viewer, sticky cost panel on wide screens and a sticky booking bar below 860 px, booking table that stacks below 640 px, empty, error, notice and skeleton states.

## Motion
CSS only, no animation library. A short page-change rise, one hero settle, hover zoom on photographs only for fine pointers, and blocks easing in on scroll where `animation-timeline` is supported. Text moves but does not fade. `prefers-reduced-motion` turns everything off.

## Considered and rejected
Suggestions from the design skills that were not taken: glassmorphism and a teal palette, Google Fonts (the content security policy blocks them), GSAP (one motion approach, no new dependency), fade-up on every element, uppercase eyebrow pills and nested double borders.
