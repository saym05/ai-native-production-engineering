# Asset provenance

| Asset | Source | License | Purpose | Edits |
|---|---|---|---|---|
| fonts/Geist-Variable.woff2, fonts/GeistMono-Variable.woff2 | npm package `geist` 1.10.0 (Vercel) | SIL OFL 1.1 (`fonts/OFL-LICENSE.txt`) | Deck typography, bundled for offline use | none |
| fonts/Geist-Regular.ttf, fonts/Geist-SemiBold.ttf | same package | SIL OFL 1.1 | Optional install for PPTX editing | none |
| screens/demo-card-flagged.png | Turaq web app running locally, http://localhost:5173, captured with Playwright on 2026-12-15 | project's own | Slide 1 | cropped to one card; photograph and link row hidden, card width fixed at 460 px |
| screens/demo-search-cards.png | same app and date, district Almaly, max total 320000, 2 rooms | project's own | Slide 7, product summary | cropped to the three result cards; photographs and link rows hidden, card width fixed at 402 px |
| screens/demo-search-page.png | same session | project's own | Spare full-page capture | none |
| screens/grafana-final-run.png | Grafana in the local kind cluster through a port-forward, Explore view, namespace turaq-dev, 2026-12-12 14:52 to 15:12 UTC (the final seven-tier load run), captured 2026-12-12 | project's own | Infrastructure summary | four panels combined into one image with titles |
| screens/grafana-p95.png | same capture, p95 panel | project's own | Slide 9 | cropped to the panel |
| diagrams/app.png, agent.png, infra.png | rendered from `source/diagrams.py` by `source/export-infographics.mjs` | project's own | Summaries | none |

The app screenshots show invented listings created by `scripts/seed_demo.py` (titles start with DEMO). No real person's data, email address or token appears in them.
