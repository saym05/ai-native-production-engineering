# Final QA report

The dated checks below cover earlier builds. For the 17 December release, see the [evidence register](evidence-register.md) and [checkpoint](../../docs/PROJECT-CHECKPOINT.md).

## 2026-12-15, after the client changes

One Windows 11 laptop, the app running locally. All listings are invented.

| Check | Result |
|---|---|
| Backend tests, strict types, lint, migration check | 155 passed, clean |
| Web unit tests, lint, build | 53 passed, clean |
| Browser tests | 12 passed in one run |
| Accessibility (axe, 102 scans, 17 page states, 3 languages, 2 sizes) | 0 violations; 12 colour-contrast results it could not measure, not checked by hand |
| Filters and sorts against the 70 listings | 49 checks passed |
| Page review at three widths and three languages | 63 page views: no sideways scroll, console errors or broken images |
| Deck slides at 1920x1136, 1920x1080, 1366x768, 1280x720, 2560x1440 | No overflow |
| Deck keys, reduced motion, offline (`file://`, network off) | Navigation works, 0 running animations, 0 network requests, 0 script errors |
| Demo script search, run through the form on the running app | Totals and move-in costs as written; utilities flag on the third card |
| Summaries | product 3, development 3, infrastructure 2 pages |
| PPTX validity and rendering | `validate.py` passed; LibreOffice render, all 9 slides viewed |

Not re-run for this rebuild: the pattern scan of PDF text, PDF metadata and PPTX XML for personal data (only text files were searched). The design review of the client changes was done by the agent that wrote them. Gstack design review was run afterwards and its four fixes are in `docs/product/design-audit-2026-12-15.md`; the deck screenshots were taken before those fixes.

The sections below are from 2026-12-13.

Date: 2026-12-13, rebuilt after the sandbox, deploy drill, pricing and unit economics work. In this last rebuild the checks re-run were: build lint, evidence check, overflow at 1920x1136, PDF page counts, and a visual pass over all 9 slides in both the deck PDF and a LibreOffice render of the PPTX. Other rows below are from the earlier rebuild the same day. Scope: the presentation files under `presentation/`, built from `source/`. This report says nothing about the quality of the product beyond what `requirements-matrix.md` records.

## Checks performed

| Check | Method | Result |
|---|---|---|
| Section order (Product, Architecture and AI process, one demo, Infrastructure and load) | slide list in `source/deck_content.py` | Pass |
| Time budget | `build.py` sums per-slide seconds and fails above 420 s | 6:25 planned. Not rehearsed by people |
| One feature demo only | slide 7 is the only demo slide | Pass |
| Claims have sources | `source/evidence.py` fails on a slide ID without a row or a missing file | Pass, 40 rows. The check proves a source exists, not that each sentence matches it; that was a manual reading |
| HTML overflow and clipping | `shots.mjs` at 1920x1136, 1920x1080, 1366x768, 1280x720, 2560x1440 | Pass, no overflow reported |
| Keyboard, reduced motion, offline | Playwright from `file://` with the network off: ArrowRight, PageDown, ArrowLeft, End, Home | Pass: navigation works, 0 running animations with reduced motion, 0 network requests, 0 script errors |
| Deck PDF | Playwright print, every page rendered with PyMuPDF and viewed | Pass, 9 pages |
| PPTX validity | pptx skill `validate.py` | Pass |
| PPTX rendering | LibreOffice headless to PDF, all 9 slides viewed | Pass |
| PPTX editability | native text boxes, tables, shapes, connectors and one bar chart; app and Grafana screenshots are pictures; speaker notes on 9 of 9 slides | Pass |
| Summaries | page count with PyMuPDF, pages viewed | product 3, development 3, infrastructure 2 (limit 3 each) |
| Personal data and secrets | pattern scan of text files, PDF text and metadata, PPTX XML; screenshots viewed | One local drive path in an older audit file, removed. No email address, user name or token found |

## Fixes made during QA

- Load slide: the fixes list and caption overflowed; rows were laid out side by side.
- Infrastructure slide: diagram height reduced so the result row fits.
- PPTX: theme shadows removed from shapes; chips widened.
- Design review (below): larger diagram sub-labels and status chips, a chart caption that states what the curve shows.

## Design review

Skill `ux-ui-agent-skills:design-review`, applied to the rendered slides by the same agent that built them, so it is a self-review and not an independent one. Scores are judgments, not measurements.

| Dimension | Weight | Score of 10 |
|---|---|---|
| Visual hierarchy | 20% | 8 |
| Consistency | 20% | 8 |
| Accessibility | 20% | 7 |
| Usability | 20% | 8 |
| Responsiveness | 10% | 6 |
| Performance | 10% | 9 |
| Weighted | | 7.7 |

Contrast, computed from the WCAG formula: muted grey on page 5.59:1, secondary text 7.49:1, blue on page 6.27:1, white on blue 6.78:1, orange on tint 6.54:1. The kit's `check_no_emoji.py` passed on `index.html` and `styles.css`.

| Severity | Finding | Action |
|---|---|---|
| Major | Diagram sub-labels and chips were small for a projected room | Enlarged |
| Major | Grafana axis labels on slide 9 cannot be read from a seat | Caption now states the reading; the table above carries the numbers |
| Minor | Diagram sub-labels and footnotes remain the smallest text | Left; speakers do not rely on them |
| Minor | Fixed 16:9 canvas, not designed for phones | Left; the deck is for a projector |
| Enhancement | Screenshot text on slide 7 is small | The live demo is zoomed; the slide is the fallback |

## Not checked

- Rendering in Microsoft PowerPoint or Keynote; only LibreOffice was available.
- A real projector.
- Screen reader use of the HTML deck or the PPTX.
- Spoken timing with the team.
- Russian wording by a native speaker.
