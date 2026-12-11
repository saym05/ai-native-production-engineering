# AI-Native Production Engineering — Final Team Project

Course capstone: take a product from market signal to a validated, AI-native, load-tested application on a `.kz` domain with Kubernetes, OpenTelemetry and phone-triggered feature delivery. The official brief is in [`presentation/source/final-project-requirements.md`](presentation/source/final-project-requirements.md).

> **Status (2026-12-11):** repository initialized. Product name, team, application source and live URLs will be added as they are committed. Nothing in this README is a claim about features that are not yet in the repo.

## Live URLs

| Environment | URL | Status |
|---|---|---|
| Production frontend | _not yet deployed_ | — |
| Production API | _not yet deployed_ | — |
| DEV (phone-deployed) | _not yet deployed_ | — |
| Observability | _not yet deployed_ | — |

## Repository layout

| Path | Contents (required by the brief) |
|---|---|
| `docs/product/` | gstack outputs, Mom Test script / log / synthesis, AI-era validation proof, unit economics, `CHANGELOG.md` |
| `docs/specs/` | `PRD.md`, `ARCHITECTURE.md`, `DATA_MODEL.md`, `openapi.yaml` |
| `docs/adr/` | Architecture Decision Records |
| `docs/agents/` | `SKILLS_INVENTORY.md`, orchestrator graph, run traces, `$/feature` FinOps log |
| `.agents/skills/` | 2–3 custom `SKILL.md` packages |
| `docs/load-testing/` | user-simulation suite and `REPORT.md` for 1K–100K tiers |
| `infra/`, `docs/infra/` | IaC, Kubernetes manifests, TLS/DNS proof, backup drill, postmortem, runbooks, FinOps |
| `presentation/` | defense deck, three grading infographics, speaker notes, audit files |

## Workflow rules

1. Every change starts from a labeled GitHub Issue (`product`, `spec`, `feature`, `bug`, `ai-agent`, `skills`, `e2e-test`, `integration-test`, `load-test`, `infra`, `security`, `phone-triggered`, `observability`, `docs`, `presentation`, `chore`).
2. Work happens on a branch named `<type>/<issue>-<slug>`. No direct pushes to `main`.
3. PRs reference the Issue: `Closes #N` when the PR finishes it, `Refs #N` otherwise.
4. Deadline: commits after **17 December, 23:59** do not count.

## Secrets policy

- No `.env` files, keys, tokens or cloud credentials in Git. Only `.env.example` with placeholders.
- `.gitignore` blocks env, key, kubeconfig and Terraform state files.
- Local guard: `git config core.hooksPath scripts/hooks` enables a pre-commit hook that rejects `.env` files and runs `gitleaks`.
- CI guard: `.github/workflows/secret-scan.yml` runs `gitleaks` on full history for every PR.

## Quickstart

To be added with the application source.
