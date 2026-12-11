# Final QA report

Date: 2026-12-11. Scope: presentation files as built from `source/` with no project evidence yet. This report covers the quality of the presentation files only; it says nothing about the engineering project, which has no committed evidence.

## Checks performed

| Check | Method | Result |
|---|---|---|
| Section order (Product, Arch + AI, 1 demo, Infra + load) | slide list in `source/deck_content.py` | Pass |
| Time budget | build step sums per-slide seconds, fails above 420 s | Pass: 6:38 planned. Not rehearsed by people yet |
| One feature demo only | slide 7 only demo slide | Pass (feature not chosen yet) |
| Invented numbers | every result slot shows Missing evidence / untested; register in `evidence-register.md` | Pass |
| Text overflow / clipping, HTML | Playwright at 1920x1136, 1920x1080, 1366x768, 1280x720, 2560x1440; element bounds vs footer | Pass, 0 overflow |
| Console errors, failed requests, offline | Playwright from file:// | Pass: 0 errors, 0 network requests; fonts bundled locally |
| PDF export | Playwright print, 9 pages 1920x1080, PyMuPDF render of every page | Pass |
| PPTX validity | pptx skill `validate.py` | Pass |
| PPTX visual | LibreOffice render of all 9 slides | Pass after fixes (title/lead overlap, chip collisions, label wrap) |
| PPTX editability | native text boxes, tables, freeform connectors, notes pane | Pass. No images used |
| PDF / PPTX / HTML consistency | same content source and diagram geometry for all three | Pass. Font differs by design: Geist in HTML/PDF, Calibri in PPTX |
| Contrast | ux-ui-agent-skills `contrast.py` | Muted grey failed (4.47:1), fixed to #5c6370 (5.59:1). Other pairs 6.3:1 to 16.6:1 |
| Emoji and em/en dashes | `check_no_emoji.py` + Python scan of all .md | Pass |
| Reduced motion and print | CSS `prefers-reduced-motion`; print media disables all animation | Pass (verified via PDF output and reduced-motion screenshots) |
| Infographic page limit | PyMuPDF page count | product-info 2, dev-info 2, infra-info 2 (limit 3) |
| Secrets | gitleaks dir + git, pre-commit hook | Pass: no leaks |
| Independent design review | `ux-ui-agent-skills:design-critic` agent on rendered pages | 8 defects reported; 6 fixed (product name colour, per-row chip noise, load table styling, vertical balance, infra label size, PPTX hairlines), 2 already fixed in a newer render |

## Not performed

- Live projector test and human rehearsal timing.
- Animation frame-rate profiling (only transform/opacity animations and one rAF loop are used).
- Screenshots of the real product, GitHub evidence, dashboards or load tests: none exist yet.
- Hyperlink check: the deck has no external links.
- Spelling review of Russian notes by a native speaker.

## Known limitations

- PPTX uses Calibri; Geist is bundled as TTF in `assets/fonts/` if the team wants to install it.
- PPTX caption chips are positioned by estimated text width and may shift slightly in PowerPoint.

## Update 2026-12-11 (project audit)

The project search found no confirmed project repository (`project-identification.md`), so slide content was not changed and the deck exports were not rebuilt. Audit files updated: requirements matrix (five status values, coverage), evidence register (candidate repository section), missing materials, and a new action plan.
