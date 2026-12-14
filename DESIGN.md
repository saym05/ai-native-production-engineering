# Turaq design

The design system is recorded in [docs/product/design-system.md](docs/product/design-system.md): direction, colour, type, shape, pictures, components, motion and what was rejected. The token values are defined in `frontend/src/styles.css` (`:root`), which is the source of truth.

Rules a change must keep:

- One h1 per page; the home word and its subtitle are one heading.
- One link per listing card, named by the listing title. The round arrows are decoration.
- Every cost figure has a text label. Unknown utilities are stated, never counted as zero.
- Photographs are labelled illustrative. Nothing says or implies they show a listed flat or a district.
- Motion never leaves words clipped or faded out: entrance masks end fully open, scroll-linked clipping is for photographs only, and `prefers-reduced-motion` turns movement off. See [docs/product/motion.md](docs/product/motion.md).
- Russian, Kazakh and English must fit: check the hero word, the filter bar and the header at 360, 768, 1100 and 1280.
