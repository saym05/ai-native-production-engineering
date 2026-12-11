# Presentation Structure (draft, no project data yet)

Slides follow the official Part A order. `[REPO]` marks a slot that must be filled from the repository. Nothing in a slot is allowed to be filled from memory or estimates.

| # | Official section | Slide | Time | Core content | Evidence required from repo | Visual |
|---|---|---|---|---|---|---|
| 1 | Product | Product and team | 0:10 | Name, one-line value, team, course | `[REPO]` README, team list | real product screenshot |
| 2 | Product | Problem, market, gap | 0:38 | Origin, ICP, Track A/B, reference product, gap vs generic AI wrapper | P1, P5, anti-wrapper proof | one competitor comparison strip |
| 3 | Product | Validation and traction | 0:58 | gstack changes, Mom Test count, validated pains, 3+ AI-era proofs, users, WTP, iterations | P2-P4, P7-P9 | big achieved-vs-required numbers; mark any gap |
| 4 | Architecture + process | Application architecture | 0:38 | Only components that exist | V1, V10 | SVG diagram, animated data flow |
| 5 | Architecture + process | AI-native pipeline | 0:52 | Spec, Context, Loop, Graph; real graph vs required reference graph | V1-V3, V6 | SVG graph, progressive reveal; unimplemented nodes greyed and labeled |
| 6 | Architecture + process | Skills, QA, mobile-to-dev | 0:38 | Skills count, custom skills, gates, phone flow | V4, V5, V7, V8, V10 | phone screenshots, PR evidence |
| 7 | Demo | Single key feature | 0:58 | Pick from interview evidence | demo-script, backup video | live demo; screenshots as fallback |
| 8 | Infra + load | Production infrastructure | 0:42 | Real deployment only | I1-I11 | SVG diagram + 1 OTel screenshot |
| 9 | Infra + load | Load tests and bottleneck | 1:06 | 7 tiers, VUs vs users, p95, errors, one bottleneck with before/after | V11, V12 | table + 1 chart; untested tiers marked UNTESTED |
| | | **Total** | **6:40** | leaves 20 s buffer | | |

## Design rules for all outputs
- One system: light neutral background, one accent taken from the app brand, one sans + one mono face, local fonts only.
- Min 24 px body on a 1920x1080 canvas, one idea per slide, no emojis, no decorative glow.
- Evidence labels, consistent on every number: **Measured** / **Calculated** / **Planned** / **Missing**.
- HTML deck works offline, shows everything with animations off and in print.

## Build order once the repo arrives
1. Audit repo and fill `evidence-register.md`.
2. Extract brand, capture real screenshots.
3. Write slide content, then speaker notes, then humanizer pass.
4. Build HTML, export PDF, build PPTX, build three infographics.
5. Run QA and write `final-qa-report.md`.

## What I need from you
- Repo path or clone URL (and confirmation it is the course project).
- Team member names and who owns Product, AI, Full-stack, Infra.
- Permission to install `gh` (or a token route) if you want GitHub Issue/PR work done.
