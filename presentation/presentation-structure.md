# Presentation structure

7 minutes, nine slides, planned 6:25, in the order the brief requires.

| Slide | Section of the brief | Content | Seconds |
|---|---|---|---|
| 1 | Product | Name, one-line value, team fields, one demo listing card | 10 |
| 2 | Product | The problem as a hypothesis, the two cost formulas, alternatives | 40 |
| 3 | Product | Validation against course targets, what the reviews changed | 55 |
| 4 | Architecture and AI process | Application architecture | 40 |
| 5 | Architecture and AI process | Issue to pull request pipeline, tests, skills | 45 |
| 6 | Architecture and AI process | Telegram and Codex run, QA retry and manual publication | 35 |
| 7 | Feature demo | One feature: compare flats by monthly total | 60 |
| 8 | Infrastructure and load | Public TLS grade and local recovery drills | 40 |
| 9 | Infrastructure and load | Seven load tiers, fixes, p95 chart | 60 |

The infographics (`product-info`, `dev-info`, `infra-info`) are not presented; they are for grading and reference.

## Sources of truth

`source/deck_content.py` holds every visible string, number and speaker note. `source/diagrams.py` holds the three diagrams. `source/evidence.py` holds the evidence register and the requirements matrix.

## Rebuild

From the repository root:

```bash
python presentation/source/build.py          # index.html
python presentation/source/build_pptx.py     # final_presentation.pptx
python presentation/source/notes.py          # speaker notes and speaking plan
python presentation/source/evidence.py       # evidence register and matrix
cd presentation/source
npm ci && npm run pdf                        # final_presentation.pdf
python md2html.py && node export-infographics.mjs   # the three summaries
node shots.mjs 1920 1136 /some/temp/folder   # screenshots and overflow report
```
