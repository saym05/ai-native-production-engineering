# Security and QA audit (2026-12-12)

Issue #66, follow-up to #49. Audited `origin/main` at `7da681e`. Line numbers in the tables refer
to that commit. The audit was done by an AI agent (Claude Code) on one Windows laptop against
local code, a local API instance and a local PostgreSQL database. No production service or third
party host was tested. This is not a professional penetration test.

## Fixed

| # | Severity | Finding | Evidence | Test |
|---|---|---|---|---|
| F1 | High | With a bot token configured, `httpx` INFO logs printed `.../bot<token>/sendMessage`, and the httpx trace spans carried the same URL. Logs and spans are exported to Loki and Tempo. Latent in the committed manifests, which configure no token. Breaks AGENTS rule 5 | `backend/app/telemetry.py:65`, `:113`; URL built in `backend/app/integrations/telegram.py` | `test_outbound_urls_with_secrets_are_not_logged`, `test_bot_token_is_not_exported_in_trace_spans` |
| F2 | High | Alert delivery took the first 100 unsent rows in no defined order. Rows for users without Telegram (the default) were skipped and stayed, so once enough piled up, linked users stopped getting alerts | `backend/app/notifications.py:40-50` | `test_unlinked_recipients_do_not_block_the_outbox` |
| F3 | High | The orchestrator dev node allowed `Bash(uv run:*)`, which also permits `uv run git push`, `uv run gh pr merge` and `uv run bash`. The code comment said none of this was possible. Request text from the phone reaches that prompt. The tests check the rules against a simple prefix model of `Bash(x:*)`, not against the `claude` CLI. See R1 for what remains | `orchestrator/config.py:67-69` | `test_dev_agent_allow_list_does_not_reach_git_or_gh`, `..._still_covers_the_quality_gate` |
| F4 | Medium | Model and QA subprocesses inherited the bot token and speech-to-text key | `orchestrator/llm.py:116`, `orchestrator/tools.py:37` | `test_commands_run_on_agent_code_do_not_see_bot_secrets`, `test_claude_cli_does_not_receive_bot_secrets` |
| F5 | Medium | The pre-push secret scan looked only at final file contents. A key committed in attempt 1 and removed in attempt 2 would still be pushed | `orchestrator/tools.py:291-313` | `test_secret_in_an_earlier_commit_fails_the_scan`, `test_history_scan_fails_closed_when_the_base_branch_is_missing`; also run once with real gitleaks 8.30.1 |
| F6 | Medium | Two overlapping background deliveries could send the same alert twice | `backend/app/notifications.py:40-50` | `test_a_notification_being_delivered_is_not_sent_twice` |
| F7 | Medium | A slot time without a timezone returned 500 | `backend/app/schemas.py:133` | `test_slot_without_a_timezone_is_a_validation_error` |
| F8 | Medium | PyJWT 2.14.0 had two medium advisories (CVE-2026-101918, CVE-2026-102275). Now 2.15.0. Neither was shown to be exploitable here | `backend/pyproject.toml:15` | Trivy lockfile scan |
| F9 | Medium | Third-party actions were pinned by a movable tag (the CSO method rates this High; these workflows use no repository secrets, but `containers` can write security events and the build cache) | `.github/workflows/{ci,containers,e2e,infra}.yml` | `test_third_party_actions_are_pinned_to_a_commit` |

## Open (reported, not fixed)

| # | Severity | Finding | Evidence | Suggested next step |
|---|---|---|---|---|
| R1 | High | The orchestrator is not a sandbox. `pytest`, `alembic`, `uv sync`, `npm ci` and `npm run` execute code or dependencies the model wrote, with the host user's rights, including `gh` credentials. `git diff --no-index` and `--output` can read or write outside the worktree. A login shell (`bash -lc`) can re-export variables set in the profile. The host's own Claude settings may allow more than `--allowedTools` (not checked) | `orchestrator/config.py`, `orchestrator/tools.py` | Run real runs in a throwaway VM or container with a token limited to one repository |
| R2 | Medium | Spend is capped per run ($3), not per day. Each new chat message starts a new run. A timed-out CLI call records $0. After a crash Telegram redelivers the unconfirmed message, which starts a second run (from code reading) | `orchestrator/config.py:32`, `orchestrator/telegram_bot.py:204` | Daily ceiling persisted on disk; confirm the offset before running |
| R3 | Medium | The JWT secret has a public default and the API starts with it in any environment. Kubernetes requires the Secret key; Compose uses the default and publishes port 8000 on all interfaces | `backend/app/config.py:13`, `docker-compose.yml:17,60` | Refuse the default outside `local` and `compose`; bind Compose ports to 127.0.0.1 |
| R4 | Medium | On-call `/alert` and `/packets` need no authentication and there are no NetworkPolicies. Any pod can trigger phone messages and, with a key set, model calls. The alert's environment label is put into PromQL and LogQL unescaped | `scripts/ops/oncall/responder.py:191,245,264,431` | Shared secret on the webhook, allow-list `dev`/`prod`, rate cap, NetworkPolicy |
| R5 | Medium | One renter can book every slot of a listing (7 of 7 in the test). No per-renter limit; the lister cannot cancel a booking (404) | `backend/app/routers/bookings.py:32,65` | Limit active bookings per renter and listing; let the owner cancel |
| R6 | Medium | A lister can move the price up and down to send watchers repeated "price drop" messages (3 drops, 3 notifications) | `backend/app/routers/listings.py:229` | One alert per listing and user per day, or compare with the lowest recent total |
| R7 | Medium | Overlapping slots are accepted (only the exact start time is unique), so two renters can hold overlapping viewings | `backend/app/models.py:110` | Exclusion constraint on the time range (new migration) |
| R8 | Low | Unauthenticated or signed-in 500s: listing id `99999999999`, `min_total=99999999999999999999`, a NUL byte in `city` or `display_name`, a non-ASCII webhook secret header. Bodies are generic, no internals leak | `backend/app/routers/listings.py:119,206`, `backend/app/integrations/telegram.py:36` | Bound integer parameters, reject NUL, compare bytes |
| R9 | Low | Commission is stored with 2 decimals but the create response uses the unrounded value: `move_in_kzt` was 112346 on create and 112351 on read for rent 100001 at 12.345% | `backend/app/routers/listings.py:185` | `decimal_places=2` on the input, or quantize before computing |
| R10 | Low | `max_total` includes listings whose utilities are unknown, filtered on rent alone (flagged `monthly_total_complete=false`) | `backend/app/routers/listings.py:115` | Product decision: default `complete_only`, or label in the filter |
| R11 | Low | Account enumeration: register answers 409, and login is faster for unknown emails (timing from code reading, not measured). 30 wrong passwords in a row all got 401: rate limits exist only at the ingress | `backend/app/routers/auth.py:31,55` | App-level limit on login |
| R12 | Low | No logout or token revocation; tokens live 24 h in `sessionStorage`. Telegram link codes never expire | `backend/app/config.py:14`, `backend/app/routers/auth.py:71` | Expiry on link codes; shorter token life |
| R13 | Low | The anonymous funnel limit is shared by everyone: one client can use it up (429 for all) or inflate the counts | `backend/app/funnel.py:20` | Accept and note it next to the metrics, or limit per address at the edge |
| R14 | Low | `/docs` is served; the API sets no CSP or Referrer-Policy itself (the ingress does); uvicorn access lines hold client IPs and query strings; trace spans still hold the searched address sent to Nominatim | `backend/Dockerfile:52`, `backend/app/main.py` (being changed on another branch) | `--no-access-log`, disable docs in prod |
| R15 | Low | Archived listings and their slots are still readable and accept new alerts | `backend/app/routers/listings.py:206` | Product decision |
| R16 | Low | Alert delivery runs only after a price drop, at most 100 rows. Failed rows wait for the next drop, and a user who links Telegram later gets old alerts | `backend/app/notifications.py` | Separate delivery worker with an age limit |
| R17 | Low | The dev bot authorizes the chat, not the sender: in an allow-listed group every member can start runs | `orchestrator/telegram_bot.py:180` | Accept private chats only |
| R18 | Low | CI downloads gitleaks without a checksum. First-party `actions/*` and `github/*` are pinned by tag. Branch protection is unavailable on this repository's plan (API 403), so "never push to main" is a convention | `.github/workflows/secret-scan.yml:20` | Verify the SHA-256 |
| R19 | Low | The orchestrator's default base branch is still `feat/13-backend`, not `main` | `orchestrator/config.py:16` | Point it at `main` |
| R20 | Low | Local observability stack runs as root; Compose publishes Grafana (default admin login) and OTLP on all interfaces | `infra/k8s/observability/lgtm.yaml`, `docker-compose.yml:92` | Bind to 127.0.0.1 |

## Dependencies

| Scan | Result |
|---|---|
| `npm audit --package-lock-only` (frontend) | 0 vulnerabilities |
| `trivy fs` 0.77.0 on the three lockfiles, dev dependencies included | Starlette 0.50.0: 2 High, 2 Medium, 1 Low. OpenTelemetry API 1.38.0: 2 Medium. pytest 8.4.2: 1 Medium. PyJWT: fixed (F8) |

- Starlette High advisories (CVE-2026-48818 `StaticFiles` on Windows, CVE-2026-54283
  `request.form()`): the app uses neither, so they were judged not reachable. Upgrading needs a
  newer FastAPI and was left for a separate change.
- OpenTelemetry ReDoS advisories may be reachable through request headers when OTel is on
  (not verified). Upgrade the OpenTelemetry pins together.
- pytest is a development dependency.

## Checked without a finding

- `gitleaks git` 8.30.1 over all 54 commits of all refs: no leaks. No `.env` file is tracked
  besides `.env.example`; a search of tracked files for JWT-shaped strings found none.
- Object-level authorization, on a running instance: another lister cannot patch a listing or add
  slots (403), another renter or a lister cannot cancel a booking (404), another renter sees none
  of the first renter's alerts, anonymous calls to `/me*` get 401. The booking list filters by
  renter (read in code).
- JWT decoding pins HS256. Passwords use Argon2id. CORS did not allow a foreign origin.
- SQL goes through SQLAlchemy with bound values. No `dangerouslySetInnerHTML` in the frontend.
- Geocoding and Overpass hosts are fixed by configuration, and Overpass input is numeric.
- The on-call ServiceAccount has only `get` and `list` on pods, events, deployments and
  replicasets in the two app namespaces (read from the manifest, not queried from the cluster).
- Workflows use `contents: read` (containers adds `security-events: write`); no
  `pull_request_target`.
- Repository skills under `.agents/skills`: no prompt-injection or credential-reading patterns.

## Skills used

| Skill | Source | Run on | What it changed |
|---|---|---|---|
| `gstack-cso` (daily mode) | https://github.com/garrytan/gstack, version 1.61.0.0, commit `94993f7` | The whole repository: its phases for secrets, dependencies, CI, infrastructure, webhooks, LLM use, repository skills and OWASP Top 10 | Nothing: the skill is read-only. Its pass, together with the manual review and local red-team requests, produced F1-F9 and R1-R20 |
| `gstack-review` | same | This branch's diff against `origin/main`, with its checklist | Found that the new history scan passed when the base branch was missing (gitleaks exits 0). Fixed with a test (part of F5) |

Steps of both skills that were not run: the shell preambles (update check, telemetry, settings and
sync), external model passes (Codex), parallel verifier and specialist subagents (findings were
self-verified), questions to the user, scanning of globally installed skills, web search, and
saving reports under `~/.gstack` or `.gstack/`. The CSO STRIDE and data classification phases were
not written up. `find-security-vulnerabilities-in-code` was not used because it sends source code
to an external model provider.

## Verification

Local, Windows, PostgreSQL 17 in Docker, database `turaq_test_audit`:

- Before the fixes: 6 new backend and 8 new orchestrator test cases failed (commit `5d34e0f`).
- After: backend `52 passed`, orchestrator `57 passed`; `ruff check`, `ruff format --check`,
  `mypy` (strict) clean in both; `alembic check` reports no new operations; the exported
  `openapi.yaml` is unchanged; on-call (10) and log-export (2) unit tests pass.

## Not checked

Load and denial-of-service behaviour, the full Playwright suite, container image builds and image
scans, the running kind cluster (manifests were read only), Terraform against a cloud account,
Semgrep locally (it runs in CI), a real Telegram bot or a real orchestrator run with `claude`,
browser-based QA of the UI, and dynamic scanning tools.

## Follow-up on the open findings (2026-12-12, later the same day)

| ID | Now | What changed |
|---|---|---|
| R1 | **Open (High)**, partly reduced | The QA gate no longer receives secret-named environment variables or the `gh` config directory. It still runs model-written code on the host, and a system keyring or the filesystem stays reachable |
| R2 | Fixed (#78) | No new run once today's recorded spend reaches `TURAQ_ORCH_DAILY_MAX_USD` (default 10). The first fix never fired: it read `*/state.json` while runs are saved as `<run_id>.json`, and its test built the same wrong layout; an independent audit found it. A timed-out call still records 0 |
| R3 | Fixed | Startup fails on the public default secret outside `local` and `compose`; Compose ports bind to 127.0.0.1 |
| R4 | Partly fixed | Environment label allow-listed; NetworkPolicy admits only Alertmanager. No webhook secret or rate cap |
| R5 | Fixed | At most two upcoming viewings per renter and listing; the owner can cancel |
| R6 | Fixed | Watchers are told only about a new 24-hour low |
| R7 | Fixed | Overlapping slots are refused under a lock on the listing |
| R8 | Fixed | Invalid ids, numbers and NUL bytes give 422; non-ASCII webhook secret gives 401 |
| R9 | Fixed | Commission rounded before the move-in total is computed |
| R14 | Partly fixed | `/docs` off in prod; uvicorn access log off |
| R17 | Fixed | The dev bot ignores group chats |
| R19 | Fixed | Default base branch is `main` |
| R20 | Partly fixed | Compose ports bind to 127.0.0.1; the local observability pod still runs as root |

R10, R11, R12, R13, R15, R16 and R18 are unchanged and accepted for the course scope.

## R1 after the sandbox (2026-12-13)

| ID | Status | What changed | Evidence |
|---|---|---|---|
| R1 | **Closed for the LLM nodes and the QA gate; residual risk Medium** | They run in the container described in `docs/agents/ORCHESTRATOR.md`, Isolation. Host git refuses a repository nested in the worktree. Deploy uses trusted Dockerfiles and the cluster's own manifests | `evidence/sandbox-check.json`, `evidence/sandbox-qa-run.json`, `orchestrator/tests/test_sandbox_deploy.py` |

Left open: containers share a kernel; an LLM node can read its own Claude credential;
`docker build` of model code has network access; model code runs in the DEV namespace once
deployed, and in PROD after a human approves. No real model run has exercised the sandbox yet.

