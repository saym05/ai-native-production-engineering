# Skills, Plugins, Agents and MCP Inventory

Status: **discovery phase only** (2026-12-09). Paths use `~` for the user home folder.
"SKILL.md read" means I read the full file. Nothing below has been *used* yet, so every Actual-usage field is empty on purpose.

## 1. Environment facts (observed)

| Item | Finding |
|---|---|
| Working folder | local project folder was empty (no repo, no git) on 2026-12-09 |
| Global skills dir | `~/.claude/skills/` (103 entries, several are symlinks into `~/.agents/skills/`) |
| `~/.agents/skills/` | 10 skills (Strix security suite + `unlazy`) |
| Project skills (`.claude/skills`, `.agents/skills`) | none in the working folder |
| Subagents dir `~/.claude/agents/` | does not exist. Built-in agent types only: `ux-ui-agent-skills:design-critic`, `Explore`, `Plan`, `general-purpose`, `web-fetch`, `claude-code-guide` |
| Custom commands `~/.claude/commands/` | does not exist |
| `claude mcp list` | "No MCP servers configured" (CLI level). App-level connectors listed below are separate |
| Runtime | Node v24.19.0, Python 3.12.10, python-pptx and PyMuPDF installed, Chrome + Edge installed, Playwright browser cache present (`%LOCALAPPDATA%\ms-playwright`, chromium 1208/1234). Python `playwright` module NOT installed; Node `playwright` package not verified |
| GitHub CLI | installed 2026-12-11 (gh 2.106.1), authenticated as repo owner. gitleaks installed the same day |

## 2. Installed plugins (from `installed_plugins.json`)

brag 0.4.0, humanizer 3.1.0, replica-skill 1.0.0, lemo-opuscar, ux-ui-agent-skills 3.1.0, ui-ux-pro-max 2.15.0, taste-skill 2.5.1.

## 3. Candidate tools for the presentation (nothing used yet)

| Candidate from brief | Actual name found | Path | Available | SKILL.md read | Planned purpose |
|---|---|---|---|---|---|
| design-taste-frontend | `design-taste-frontend` (and plugin `taste-skill:design-taste-frontend`) | `~/.claude/skills/design-taste-frontend` | yes | no | **Lead design skill** for the HTML deck |
| design-taste-frontend-v1 | present | `~/.claude/skills/design-taste-frontend-v1` | yes | no | not planned (duplicate direction) |
| high-end-visual-design | present | `~/.claude/skills/high-end-visual-design` | yes | no | not planned (conflicts with restrained style) |
| minimalist-ui | present | `~/.claude/skills/minimalist-ui` | yes | no | not planned as second direction |
| brandkit | present | `~/.claude/skills/brandkit` | yes | no | extract app brand once repo is supplied |
| unlazy | present | `~/.agents/skills/unlazy` | yes | no | completion gates for the build |
| ui-ux-pro-max | `ui-ux-pro-max:ui-ux-pro-max`, `:slides`, `:design-system` | plugin cache | yes | no | `slides` for deck structure reference; must be made offline (it uses Chart.js) |
| stitch-design-taste, redesign-existing-projects | present | `~/.claude/skills/` | yes | no | not planned |
| frontend-design, canvas-design | **not found** | - | missing | - | none |
| pptx | `anthropic-skills:pptx` (plugin-provided, not in `~/.claude/skills`) | n/a | yes | no | **editable PPTX** (python-pptx is installed) |
| pdf | `anthropic-skills:pdf` | n/a | yes | no | PDF checks |
| gstack-make-pdf | present | `~/.claude/skills/gstack-make-pdf` | yes | no | candidate for PDF export, compare with Playwright print |
| animate / choreograph / animation-performance | all present | `~/.claude/skills/` | yes | no | motion for the HTML deck |
| humanizer | `humanizer:humanizer` v3.1.0 | `plugins/cache/humanizer/humanizer/3.1.0` | yes | no | final copy pass (notes, headlines) |
| deep-research | `anthropic-skills:deep-research` | n/a | yes | no | competitor/market context only |
| find-docs / Context7 | `find-docs` present; ctx7 CLI per user rule | `~/.claude/skills/find-docs` | yes | no | tech explanations |
| gstack, gstack-design-review, gstack-qa, gstack-qa-only, gstack-diagram | present | `~/.claude/skills/` | yes | no | QA and diagram review. `gstack-office-hours`, `-plan-ceo-review`, `-plan-eng-review`, `-plan-design-review` are also installed (see section 5) |
| godaudits, webapp-testing, Playwright skills | **not found** | - | missing | - | substitute: `gstack-browse`, `gstack-qa` |
| Accessibility / performance audit | `ux-ui-agent-skills:a11y-audit`, `:performance`, `:design-qa` | plugin cache | yes | no | contrast, a11y, hardcode lint gates (scripts/gate.mjs) |
| dataviz | `dataviz` | skill list | yes | no | load-test charts |
| Security (Strix suite) | owasp-top-10-testing, api-security-testing, application-security-testing, ci-security-scanning-with-strix, find-security-vulnerabilities-in-code (+4 more) | `~/.agents/skills/` | yes | no | **Not needed for the deck.** Only relevant as historical evidence if the repo shows they were used |

## 4. MCP and connectors

| Connector | State | Use for this task |
|---|---|---|
| Perplexity MCP (search) | **not installed**. Only "Perplexity Computer" dashboard importer exists, which is not a search tool | cannot be used as the research tool |
| Firecrawl (search, scrape, research papers) | available | competitor and market research, official docs |
| Canva MCP | tools listed, operation **not tested** | optional editable Canva copy. Will only claim it if actually created |
| Claude Browser (built-in) / Claude in Chrome | available | screenshots, HTML deck QA |
| Figma, Google Slides/Docs/Drive | available | not planned |
| Slack, BigQuery (finance plugin) | need auth | not relevant |

## 5. Classification (required by brief)

1. **Skills used to build the original application:** UNKNOWN until the repo is supplied. Evidence must come from the repo (`docs/agents/SKILLS_INVENTORY.md`, PRs, logs), not from this machine's install list. Note: gstack validation skills (`office-hours`, `plan-ceo-review`, `plan-design-review`, `plan-eng-review`) are installed here, but installation is not proof of use.
2. **Skills used to create this presentation:** none used yet. Recommended set below.
3. **Installed but unused:** everything above for now.
4. **Missing:** frontend-design, canvas-design, godaudits, webapp-testing, Playwright-named skills, Python `playwright`, Perplexity search MCP.

## 6. Recommendation: toolchain for the deck

One design direction, no mixing of incompatible styles.

| Job | Tool |
|---|---|
| Visual direction (Linear/Vercel-like restraint) | `design-taste-frontend` as the only style authority; brand from the app via `brandkit` once repo arrives |
| Charts (7-tier load table, latency) | `dataviz`, native inline SVG |
| Diagrams (3 required: app architecture, agent graph, infra) | hand-written SVG, reviewed with `gstack-diagram` |
| Motion | `animate` then `choreograph`; `animation-performance` for review; always with `prefers-reduced-motion` |
| HTML deck | custom HTML/CSS/JS, fully offline (no CDN fonts or Chart.js) |
| PDF | Playwright/Chrome print of the HTML (fidelity), checked with PyMuPDF; `anthropic-skills:pdf` for inspection |
| PPTX | `anthropic-skills:pptx` + python-pptx, native text/shapes, diagrams as grouped shapes |
| Copy | `humanizer:humanizer` after facts are locked |
| QA gates | `ux-ui-agent-skills` gates (lint_hardcodes, check_no_emoji, validate_contrast), `gstack-qa`, `design-critic` agent |
| Research | Firecrawl, Context7 (`ctx7`) for tech facts only |

Open issue: the three infographic `.md` files must render to <=3 pages each. Plan: constrained Markdown to PDF via headless Chrome, page count checked with PyMuPDF.
