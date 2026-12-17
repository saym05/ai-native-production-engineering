# Asset provenance

| Asset | Source | License | Purpose | Edits |
|---|---|---|---|---|
| fonts/Geist-Variable.woff2, fonts/GeistMono-Variable.woff2 | npm package `geist` 1.10.0 (Vercel) | SIL OFL 1.1 (`fonts/OFL-LICENSE.txt`) | Deck typography, bundled for offline use | none |
| fonts/Geist-Regular.ttf, fonts/Geist-SemiBold.ttf | same package | SIL OFL 1.1 | Optional install for PPTX editing | none |
| screens/demo-card-flagged.png | Turaq web app running locally, http://localhost:8080, search city Almaty up to 320000, captured with Playwright on 2026-12-15 | project's own; the photograph is living-2 by Lotus Design N Print, [Unsplash License](https://unsplash.com/license) ([source](https://unsplash.com/photos/a-living-room-filled-with-furniture-and-a-flat-screen-tv-4-7s995Kv1U)) | Slide 1 | cropped to the third card; link row hidden, card width fixed at 460 px |
| screens/demo-search-cards.png | same app, search and date | project's own | Slide 7, product summary | cropped to the three result cards; photographs and link rows hidden, card width fixed at 402 px |
| screens/demo-search-page.png | same session; illustrative photographs credited in `frontend/src/assets/photos/CREDITS.md` | project's own | Spare full-page capture | none |
| screens/grafana-final-run.png | Grafana in the local kind cluster through a port-forward, Explore view, namespace turaq-dev, 2026-12-12 14:52 to 15:12 UTC (the final seven-tier load run), captured 2026-12-12 | project's own | Infrastructure summary | four panels combined into one image with titles |
| screens/load-p95-2026-12-17.png | chart drawn from `docs/load-testing/results/rerun-2026-12-17/summary.json` (protocol pass, p95 per tier) | project's own | Slide 9 | rendered from SVG at 2x |
| screens/grafana-p95.png | same capture, p95 panel | project's own | Slide 9 | cropped to the panel |
| diagrams/app.png, agent.png, infra.png | rendered from `source/diagrams.py` by `source/export-infographics.mjs` | project's own | Summaries | none |

The app screenshots show invented listings created by `backend/app/demo_seed.py` (each description says it is a demonstration). No real person's data, email address or token appears in them.
