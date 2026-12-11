# Skills inventory

Issue #22. Checked on 2026-12-11 against the machine that built this repository.

Method: read every `SKILL.md` frontmatter under `~/.claude/skills/`, the skills-CLI lock file
`~/.agents/.skill-lock.json` (`sourceUrl` per skill), the gstack clone's `.git/config`,
`~/.claude/plugins/installed_plugins.json`, `~/.claude/plugins/known_marketplaces.json`, and the
`ux-ui-agent-skills` `plugin.json`. A source URL is listed only when one of those files records
it. Otherwise the entry says "source URL not recorded locally". Usage is claimed only where a
merged PR, commit or file in this repository shows it.

## Summary

| | Count |
|---|---|
| Open-source GitHub skills used, source URL recorded locally | **7** |
| Skills used, source URL not recorded locally | 2 (`animate`, `choreograph`) |
| Skills used that are not open source | 1 (`anthropic-skills:pptx`, license "Proprietary") |
| Custom team skills in `.agents/skills/` | 3 |

The brief asks for at least 10 open-source GitHub skills in active use. The honest count is
7, or 9 if the sources of `animate` and `choreograph` are confirmed. That leaves a gap of 1 to
3. Good candidates to close it with real work are already installed: `owasp-top-10-testing` or
`api-security-testing` (Strix) for a security scan of the API, `gstack-qa` once a frontend
exists, and `gstack-review` on an agent PR.

## Used in this repository

| Skill | Source URL | Purpose here | Evidence |
|---|---|---|---|
| `gstack-office-hours` (v2.0.0) | https://github.com/garrytan/gstack (remote of `~/.claude/skills/gstack`) | Product framing: forcing questions, premise challenge, alternatives | PR #28 (merged to `main`), `docs/product/office-hours.md` on `main` (states the skill and version in its header) |
| `gstack-plan-ceo-review` (v1.0.0) | https://github.com/garrytan/gstack | Scope and ambition review of the product plan | PR #28 (merged to `main`), `docs/product/ceo-review.md` on `main` |
| `gstack-plan-design-review` (v2.0.0) | https://github.com/garrytan/gstack | Design review of the planned UX | PR #28 (merged to `main`), `docs/product/design-review.md` on `main` |
| `gstack-plan-eng-review` (v1.0.0) | https://github.com/garrytan/gstack | Architecture, test and failure-mode review | PR #28 (merged to `main`), `docs/product/eng-review.md` on `main` |
| `humanizer:humanizer` (plugin v3.1.0) | https://github.com/blader/humanizer (marketplace `blader/humanizer`) | Copy pass on speaker notes and Q&A | PR #5 (commit `b387867`), `presentation/speaker-notes-*.md`, `presentation/professor-questions.md`, usage table in `presentation/audit/skills-usage.md` |
| `design-taste-frontend` | https://github.com/Leonxlnx/taste-skill (lock file, `skills/taste-skill/SKILL.md`) | Visual direction for the HTML defense deck | PR #5, `presentation/index.html`, `presentation/styles.css`, `presentation/audit/skills-usage.md` |
| ux-ui-agent-skills plugin gate scripts `contrast.py`, `check_no_emoji.py` (plugin v3.1.0; the records name the scripts, not a specific skill) | https://github.com/plugin87/ux-ui-agent-skills (`repository` in `plugin.json`; installed from a local directory marketplace) | Contrast and no-emoji gates on the deck. `contrast.py` caught a 4.47:1 grey, fixed to 5.59:1 | `presentation/audit/final-qa-report.md` (rows "Contrast" and "Emoji and em/en dashes") |
| `animate` | source URL not recorded locally | Slide transition and entrance motion rules | `presentation/styles.css`, `presentation/presentation.js`, `presentation/audit/skills-usage.md` |
| `choreograph` | source URL not recorded locally | Ordering and overlap of multi-element entrances | `presentation/styles.css` motion block, `presentation/audit/skills-usage.md` |
| `anthropic-skills:pptx` | source URL not recorded locally (synced account skill, frontmatter license "Proprietary", so not counted as open source) | Editable PPTX deck; `validate.py` check | `presentation/final_presentation.pptx`, `presentation/audit/final-qa-report.md` (row "PPTX validity") |

Not a skill but used: the `ux-ui-agent-skills:design-critic` agent reviewed the rendered deck
(`presentation/audit/final-qa-report.md`, "Independent design review").

## Custom skills (this PR)

| Skill | Path | Purpose |
|---|---|---|
| `turaq-cost-invariants` | `.agents/skills/turaq-cost-invariants/` | Reviewer for the honest-monthly-cost and no-double-booking invariants: AST check for derived-column writes outside `apply_cost()`, mass-assignment guard on input schemas, booking index in model and migration, targeted pytest |
| `openapi-drift-auditor` | `.agents/skills/openapi-drift-auditor/` | Regenerates the OpenAPI 3.1 contract and frontend types to temp files and diffs them, classifying additive vs breaking changes |
| `otel-incident-triage` | `.agents/skills/otel-incident-triage/` | Read-only on-call packet from logs, Prometheus, Tempo and git: suspected cause, endpoint, recommended rollback |

Each helper script was run once while writing this PR. The outputs are in the PR description.

## Installed, not yet used

The "Source" column uses the same rule: recorded locally, or "source URL not recorded locally".

| Skills | Source |
|---|---|
| gstack suite, the rest: `gstack`, `gstack-autoplan`, `-benchmark`, `-benchmark-models`, `-browse`, `-canary`, `-careful`, `-codex`, `-context-restore`, `-context-save`, `-cso`, `-design-consultation`, `-design-html`, `-design-review`, `-design-shotgun`, `-devex-review`, `-diagram`, `-document-generate`, `-document-release`, `-freeze`, `-guard`, `-health`, `-investigate`, `-ios-clean`, `-ios-design-review`, `-ios-fix`, `-ios-qa`, `-ios-sync`, `-land-and-deploy`, `-landing-report`, `-learn`, `-make-pdf`, `-open-gstack-browser`, `-pair-agent`, `-plan-devex-review`, `-plan-tune`, `-qa`, `-qa-only`, `-retro`, `-review`, `-scrape`, `-setup-browser-cookies`, `-setup-deploy`, `-setup-gbrain`, `-ship`, `-skillify`, `-spec`, `-sync-gbrain`, `-unfreeze`, `-upgrade`, `_gstack-command` | https://github.com/garrytan/gstack |
| Strix security: `api-security-testing`, `application-security-testing`, `ci-security-scanning-with-strix`, `find-security-vulnerabilities-in-code`, `fix-security-vulnerabilities-with-strix`, `managed-pentesting-with-strix`, `owasp-top-10-testing`, `penetration-testing-with-strix`, `web-app-penetration-testing` | https://github.com/usestrix/strix |
| taste-skill: `brandkit`, `design-taste-frontend-v1`, `full-output-enforcement`, `gpt-taste`, `high-end-visual-design`, `image-to-code`, `imagegen-frontend-mobile`, `imagegen-frontend-web`, `industrial-brutalist-ui`, `minimalist-ui`, `redesign-existing-projects`, `stitch-design-taste`, plugin `taste-skill` 2.5.1 | https://github.com/Leonxlnx/taste-skill |
| `unlazy` | https://github.com/Leonxlnx/unlazy |
| `find-skills` | https://github.com/vercel-labs/skills |
| ux-ui-agent-skills, other skills: `a11y-audit`, `apply-aesthetic`, `data-dashboard`, `design-code`, `design-component`, `design-doctrine`, `design-review`, `design-screen`, `design-tokens`, `figma-integration`, `performance`, `token-build`, `ux-writing` | https://github.com/plugin87/ux-ui-agent-skills |
| ui-ux-pro-max plugin 2.15.0 (`ui-ux-pro-max`, `design`, `design-system`, `ui-styling`, `slides`, `brand`, `banner-design`) | https://github.com/nextlevelbuilder/ui-ux-pro-max-skill |
| replica-skill plugin 1.0.0 (`replica-recon`, `-architect`, `-design`, `-backend`, `-build`, `-test`, `-deploy`, `-launch`, `-diff`, `-brand`, `-entrepreneur`) | https://github.com/Jakeschincariol/replica-skill |
| brag plugin 0.4.0 (`brag`, `brag-slim`) | https://github.com/latent-spaces/brag |
| lemo-opuscar plugin | https://github.com/lemomo-ai/lemo-opuscar |
| `animate-expo`, `animation-performance`, `animation-vocabulary`, `apple-design`, `apple-design-skill`, `ask-sonner`, `break-ui`, `emil-design-eng`, `find-animation-opportunities`, `find-docs`, `gestures`, `improve-animations`, `learn-taste`, `mobile-native`, `pick-ui-library`, `prototype`, `remove-animations`, `review-animations`, `unslop`, `write-swift` | source URL not recorded locally |
| Synced account skills: `docx`, `pdf`, `xlsx`, `docs`, `deep-research`, `skill-creator` and others | source URL not recorded locally (account-synced, not GitHub installs) |
