# Turaq motion

Issue #107. Code: `frontend/src/motion/` (`motion.css` tokens and every animation, `reveal.ts`, `cache.ts`).

## Choice of system

React 19.3 ships `<ViewTransition>`, so page, layout and shared-element changes need no library. Entrances, hover and scroll-linked depth are CSS (`@starting-style`, `animation-timeline: view()`, `linear()` springs). Arrivals of off-screen blocks use one shared `IntersectionObserver`. GSAP and Motion were not added.

## Tokens

| Token | Value | Used for |
| --- | --- | --- |
| `--ease-out` | `cubic-bezier(0.23, 1, 0.32, 1)` | arrivals |
| `--ease-in-out` | `cubic-bezier(0.77, 0, 0.175, 1)` | things that travel on screen |
| `--ease-drawer` | `cubic-bezier(0.32, 0.72, 0, 1)` | sheets, hero curtain, shared photograph |
| `--spring` | `linear()`, damping 0.74, 3% overshoot | buttons, cards settling, small objects |
| `--dur-press` / `quick` / `base` | 120 / 160 / 280 ms | press, exit, hover |
| `--dur-page` / `shared` / `reveal` / `hero` | 460 / 560 / 800 / 1000 ms | page, photograph, arrival, first screen |
| `--stagger` | 70 ms | steps in a group, four at most |

## Moments

| Where | What moves | How |
| --- | --- | --- |
| First screen (once per visit) | header drops, hero opens like a curtain, photograph settles, headline and subtitle rise from their line, intro wipes in, card from the side, search bar from below | about 1.4 s; everything is clickable from the first frame |
| Scroll | hero photograph and headline drift, photographs unveil, district photos pan; panels, cards and list rows arrive in steps | `view()` timelines where supported; `reveal.ts` otherwise |
| Listing cards | lift with a shadow layer, photograph zoom, spring arrow | fine pointers only |
| Search and sort | old results stay dimmed while loading; cards travel to new places, leave and arrive | `ViewTransition`, only when results arrive |
| Card to listing | the same photograph travels and changes shape | shared `ViewTransition` name; `cache.ts` draws the listing at once |
| Page change | old page leaves while the new one arrives (overlapping, no blank frame) | `ViewTransition` |
| Language | crossfade and the selection pill travels | transition type `lang` |
| Phone menu, extra filters | slide and fade | `allow-discrete`, `@starting-style` |
| Gallery viewer | rises (a sheet on phones); next and previous come from their side | CSS |
| Loading | a light sweep across skeletons | CSS |
| Notices, success | notice rises, success drops in with a drawn tick | CSS |
| AI concierge | suggested prompts in steps, thinking dots, answer and its paragraphs open | CSS |

## What does not move

- Text never fades in from zero on load or scroll, so it is readable and its contrast measurable from the first frame.
- Cost figures do not count up.
- No scroll hijacking or smooth-scroll library.
- The header does not travel between pages.

## Limits

- The concierge endpoint returns one complete answer. There is no token streaming, no recommendation list and no comparison cards, so none is animated or imitated.
- Notices and success messages have an entrance and no exit: the app replaces them in place.
- The browser back and forward buttons change the page without a view transition (React skips it for history navigation).
- A shared photograph travels only when both ends are on screen.
- Browsers without View Transitions or `view()` timelines get instant changes and static photographs; nothing is hidden.
- Phones under 700 px have no scroll-linked layers or image scaling.

## Measurements

Local machine, 2026-12-15, production builds, Chromium through Playwright. "Before" is the redesign without motion (#105).

Load: 9 Mbit/s, 60 ms latency, CPU four times slower, cold cache, median of 3.

| Screen | Page | LCP before → after | CLS before → after | Transfer before → after |
| --- | --- | --- | --- | --- |
| 390 px | home | 1612 → 1640 ms | 0.02 → 0.02 | 381 → 384 KB |
| 390 px | listing | 1652 → 1744 ms | 0 → 0.009 | 486 → 489 KB |
| 1440 px | home | 1988 → 1940 ms | 0.007 → 0.005 | 770 → 773 KB |
| 1440 px | listing | 1812 → 1848 ms | 0.005 → 0.005 | 487 → 489 KB |

Build: CSS 33.7 → 42.9 kB (7.8 → 9.5 gzip), JavaScript 398.6 → 401.0 kB (118.8 → 119.7 gzip). No new dependency.

Frame times while scrolling and navigating (no load throttling): desktop median 16.7 ms on scroll, card-to-listing, back and sort. With the CPU four times slower at 390 px: scroll median 16.7 ms (p95 33 ms, no frame over 50 ms), card-to-listing and sort median 33 ms, p95 67 to 100 ms. A real mid-range phone was not measured.

## Problems found and fixed

| Found by | Cause | Fix |
| --- | --- | --- |
| recording, then a long-frame trace | arrivals measured each element while the page was being built, forcing layouts; desktop home LCP went 1852 → 2456 ms | the `IntersectionObserver`'s first report supplies the positions |
| frame-time script, phone | scroll-linked layers and image scaling on a slow processor (median 33 ms) | off below 700 px (median 16.7 ms) |
| recording frames | old page faded out before the new one appeared | the two overlap |
| request timing | a search submit animated unchanged cards, and React held the request until the transition ended | cards animate only for the `results` transition type |
| recording | the first-screen sequence replayed on every return home | once per visit |
| recording | extra phone filters slid across the button below | fade only |

## Evidence

Contact sheets cut from screen recordings, in [../evidence/ui/motion-107/](../evidence/ui/motion-107/): first screen, scroll, card to listing, page change, concierge waiting state (stubbed server; no model was called). The `.webm` recordings are not committed.

Not in the recordings: booking a viewing, the bookings list, the lister pages and the loading skeletons. Their animations are CSS covered by the browser tests for function, not reviewed frame by frame.

Checks: unit tests, type check, lint, the browser tests including the axe scan, no horizontal overflow, and reduced motion (no movement, same content).

## Skills applied

| Skill | What it changed here |
| --- | --- |
| animate (Emil Kowalski) | frequency and purpose gate, easing and duration tables, `scale(0.96)` entrances, reduced motion shipped with each effect |
| choreograph | one entrance per container, order by importance on the first screen, exits shorter than entrances, overlapping page change |
| animation-performance | composite properties only, the diagnosis steps behind the table above |
| Impeccable (animate and delight references) | states that answer actions (drawn tick, thinking dots, shared photograph), no decorative loops |
| UI/UX Pro Max (motion searches) | shared tokens, honour reduced motion, no scroll-jacking |
| Frontend Design, high-end-visual-design | one orchestrated opening, spring and drawer curves; their film grain, blur entrances and nested bezels were not taken |
| gstack design review | its motion checklist applied by hand to the recordings; its own browser and fix loop were not run |
