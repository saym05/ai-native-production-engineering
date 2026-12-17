# Orchestrator

Issue #21. Code: `orchestrator/` (separate uv project, stdlib only at runtime).

The orchestrator is a deterministic state-graph runner. Each node returns an outcome string,
and the next node comes from the edge table `EDGES` in `orchestrator/graph.py`. No model
decides control flow. By default, LLM nodes call headless Claude Code (`claude -p --output-format json
--max-turns N --max-budget-usd X`). Every GitHub, git, QA and secret-scan side effect is
done by the runner, never by the model.

## Graph

Generated from `EDGES` with `python -m orchestrator mermaid`.
`tests/test_cli_docs.py::test_orchestrator_md_mermaid_matches_code_exactly` fails if this block
and the code drift apart.

```mermaid
flowchart LR
    intake["1. Intake and Necessity Validator"]
    user_reply["Ask or push back"]
    pm["2. PM and Spec agent"]
    eng_review["3. Eng review"]
    dev["4. Dev agent, isolated worktree"]
    qa["5. QA and security"]
    red_team["5a. Adversarial QA agent"]
    browser["5b. Browser E2E"]
    escalate["Escalate to human"]
    deploy_dev["6. Deploy to DEV and open PR with evidence"]
    human_gate["Human approval gate"]
    deploy_prod["7. Promote the DEV image to PROD"]
    intake -->|approved| pm
    intake -->|clarify / rejected| user_reply
    intake -->|driver error / budget exhausted| escalate
    user_reply -->|user answered| intake
    pm -->|spec committed| eng_review
    pm -->|driver error / budget exhausted| escalate
    eng_review -->|plan| dev
    eng_review -->|driver error / budget exhausted| escalate
    dev -->|committed| qa
    dev -->|driver error / budget exhausted| escalate
    qa -->|fail and retries left| dev
    qa -->|retries exhausted / budget exhausted| escalate
    qa -->|tests and scan pass| red_team
    red_team -->|defensive checks pass| browser
    red_team -->|regression or security failure| escalate
    browser -->|Chromium verified| deploy_dev
    browser -->|missing browser evidence| escalate
    deploy_dev -->|PR opened| human_gate
    deploy_dev -->|push, PR or DEV rollout failed| escalate
    human_gate -->|human approval| deploy_prod
```

Changes from the graph in requirements 2.3:

- Every LLM node also has a `driver error / budget exhausted` edge to escalation. A failed
  CLI call (auth, crash, timeout) or an empty budget stops the run there, and no later node
  runs on missing output.
- `user_reply -> intake` (user answered): a clarification answered from the phone or the CLI
  goes back through intake before any dev budget is spent.
- `deploy_dev` builds the run's images with the trusted Dockerfiles, rolls them out to the
  `turaq-dev` namespace of the local kind cluster, runs a smoke check, restores the previous
  images if either fails, then opens the PR. DEV is a local cluster, not a public host.
- `human_gate` is a pause. `deploy_prod` runs only after `python -m orchestrator approve
  <run_id> --by <name>` or `/approve <run_id>` from an allow-listed Telegram chat, and
  promotes the same images to `turaq-prod`. The orchestrator never merges.
- Drill on 2026-12-13, run by hand with `KindDeployer`, not by an agent run: a healthy commit
  rolled out to `turaq-dev` in 64 s; a commit whose readiness check raises timed out and the
  previous images were restored ([evidence](../infra/evidence/deploy-rollback-drill.txt)). PROD
  promotion is covered by tests only.

## Nodes

| Node | What it does | Model call |
|---|---|---|
| intake | Necessity validator. Reads PRD and architecture, returns `approve`, `clarify` (up to 3 questions) or `reject` as JSON | yes, read-only tools |
| user_reply | Posts the rejection or the questions on the Issue (and in Telegram). Status `rejected` or `awaiting_user` | no |
| pm | Creates the isolated worktree `.orchestrator/worktrees/<run_id>` on branch `agent/<issue>-<slug>` from `origin/main`, then has the model update `docs/specs/PRD.md` and `ACCEPTANCE.md`. Commits `docs(spec): ... Refs #n` | yes, edit tools |
| eng_review | Implementation plan: files, route, schema, authz, tests, risks | yes, read-only tools |
| dev | Implements in the worktree and runs the QA command itself. The runner commits `feat: ... Closes #n` | yes, edit tools plus `uv run` |
| qa | `cd backend`: ruff, mypy, pytest, `alembic upgrade head` and `alembic check` (disposable test database), then an OpenAPI regeneration that must leave `openapi.yaml` unchanged; frontend lint/typecheck/test/build if `frontend/package.json` exists, `gitleaks dir` on every changed file and `gitleaks git` over the branch commits. Fails if dev committed nothing | no |
| red_team | Run the independent defensive regression suite and verify the unchanged bug test | no |
| browser | Verify a disposable preview with Chromium before publication or DEV rollout | no |
| deploy_dev | Build, roll out to DEV (migration Job, image update, rollout status, smoke, rollback on failure), `git push`, `gh pr create` with the spec diff, test report, gitleaks summary, DEV result and a per-node cost table | no |
| human_gate | Status `awaiting_human_approval` | no |
| deploy_prod | Promotes the DEV images to PROD with the same rollout and rollback. Status `promoted_to_prod` or `escalated` | no |
| escalate | Status `escalated`. Comments the reason on the Issue | no |

## Isolation

For the default Claude driver, `orchestrator/sandbox.py` runs each model node and QA in Docker.

| Restriction | How |
|---|---|
| Files | only the run's worktree is mounted; its `.git` pointer is read-only; nodes without a worktree get a `git archive` of tracked files |
| Privileges | uid 1000, all capabilities dropped, `no-new-privileges`, read-only root, pid, memory and CPU limits |
| Credentials | LLM nodes get `CLAUDE_CODE_OAUTH_TOKEN` or `ANTHROPIC_API_KEY` only; the QA gate gets none; the host `gh` login, SSH keys and other variables are never passed |
| Network | an `--internal` network with a throwaway Postgres; LLM nodes may use a proxy that connects to `api.anthropic.com:443` and refuses everything else |

Real escape attempts: [`docs/security/evidence/sandbox-check.json`](../security/evidence/sandbox-check.json).
The full QA gate passing inside it: [`sandbox-qa-run.json`](../security/evidence/sandbox-qa-run.json).

Limits: containers share the Docker Desktop VM kernel; model-run code in an LLM node can read
that node's one Claude credential; `deploy_dev` builds the model's code with `docker build`,
which has network access but no host mounts or secrets. `TURAQ_ORCH_SANDBOX=none` turns the
sandbox off and is for debugging only.

The allowed tools are still listed per node in `orchestrator/config.py`.

## Codex CLI and quota recovery (#23)

[Codex exec](https://developers.openai.com/codex/noninteractive/) is optional.
Choose `--driver codex` or follow [the phone setup](PHONE.md). Use the same driver and
runs directory when resuming with `python -m orchestrator resume RUN_ID --driver codex`.
Quota exhaustion is a checkpoint inside the current model node. It causes no graph transition.
The saved status is `quota_paused`. The caller must explicitly resume after reset.

Codex uses the local ChatGPT login. Each call uses an ephemeral native Codex sandbox on a
temporary archive of committed files. This isolation differs from the Docker controls above.
The CLI runs under the host account. Use a trusted machine and trusted requests.
All stages use read-only mode. The runner supplies source excerpts for listing features.
PM and dev return JSON edits with an exact, unique anchor for each replacement.
Only the runner writes the snapshot. PM can return edits to PRD and acceptance criteria.
Dev imports Python files under backend/app and backend/tests. The runner exports OpenAPI
and TypeScript in the QA container. Failed model calls discard the snapshot. Deletions
are unsupported. Use another workflow for migrations and frontend feature work.
The sandbox QA image and internal database network must exist before dev export.

One CLI turn per call, timeout 900 seconds. Usage comes from JSONL turn events.
Cached input is a subset of input tokens. Subscription usage has no per-call USD value.
CLI summaries use null and PRs show n/a. Zero in the legacy numeric accumulator means
no reported dollar charge. The USD caps below cannot meter ChatGPT plan units.
Check your account's remaining allowance and credits before a run.

## Hard budgets (`orchestrator/config.py`)

| Budget | Value |
|---|---|
| QA to dev retries | 2 (so at most 3 dev attempts) |
| Total USD per run | 3.00 (`--max-budget-usd` overrides it) |
| intake | 3 turns, $0.15 |
| pm | 12 turns, $0.45 |
| eng_review | 8 turns, $0.30 |
| dev | 40 turns, $1.20 per attempt |

Each call gets `--max-budget-usd min(node cap, run budget left)`. After every call the
runner adds the reported `total_cost_usd` to the run total. The next LLM node, or the QA retry
decision, escalates with `budget_exhausted` when less than $0.01 is left, so a CLI overshoot
cannot buy another call.

Driver success is keyed on `is_error`, not on `subtype`. The CLI on this machine returned
`"subtype": "success"` together with `"is_error": true` on an authentication failure. That
payload is kept as `orchestrator/tests/fixtures/claude_auth_error.json` and tested.

## Durable state and resume

`docs/agents/runs/<run_id>.json` is written with an atomic replace when a run starts, before
every node (so a crash leaves `current_node` pointing at the node that was running) and after
every transition. It holds:

- `request`, `issue`, `branch`, `worktree`, `status`, `current_node`, `retries`, `budgets`
- `stages[]`: node, attempt, start/end time, `duration_s`, outcome, and for LLM nodes
  `total_cost_usd`, `usage` (input, output, cache read, cache creation tokens), `num_turns`,
  `duration_ms`, `session_id`, the caps used, and the error text if any
- `transitions[]`: from, to, outcome, timestamp
- `totals`: cost, tokens, turns and model time summed over the run
- `artifacts` (intake decision, eng plan, spec diff, last QA failure) and `result` (PR,
  test summary, security summary, escalation reason, reply text)

## Commands

From the repository root (the package imports as `orchestrator`):

```bash
uv run --project orchestrator python -m orchestrator run \
  --title "Show price history on a listing" --body "..." --labels backend
uv run --project orchestrator python -m orchestrator run --issue 42 --title "..."  # existing Issue
uv run --project orchestrator python -m orchestrator resume <run_id>      # after a crash
uv run --project orchestrator python -m orchestrator answer <run_id> --text "..."  # clarification
uv run --project orchestrator python -m orchestrator approve <run_id> --by <name>
uv run --project orchestrator python -m orchestrator mermaid
# Same graph with every side effect faked (no claude, gh, git or files in the repo):
uv run --project orchestrator python -m orchestrator run --title Demo --driver fake
```

Before the first real run:

```bash
uv run --project orchestrator python -m orchestrator sandbox-build   # again after dependency changes
uv run --project orchestrator python -m orchestrator sandbox-check
claude setup-token        # then set CLAUDE_CODE_OAUTH_TOKEN in the shell, never in a file
```

The preflight needs `git`, `gh`, `uv`, `gitleaks`, `docker` and the credential, and stops before
any Issue is created. Environment overrides: `TURAQ_ORCH_BASE_BRANCH` (default `main`),
`TURAQ_ORCH_DAILY_MAX_USD` (default 10), `TURAQ_ORCH_GITLEAKS`, `TURAQ_ORCH_DEPLOY=none`
(push and PR only) and `TURAQ_ORCH_KUBECTL`, for example
`docker exec -i turaq-control-plane kubectl --kubeconfig /etc/kubernetes/admin.conf` when
Windows has reserved the API server port.

Every run without `--issue` starts by creating an Issue with labels `feature`, `ai-agent`, any
`--labels`, and `phone-triggered` when the source is the phone.

Checks for the orchestrator itself:

```bash
cd orchestrator && uv run ruff check . && uv run mypy . && uv run pytest -q
```

`test_fake_scenarios_cover_every_edge_in_the_table` runs every scenario with the fake
driver and asserts that the set of `(from, outcome)` pairs actually taken equals `EDGES`. The
scenarios: the happy path stopping at the human gate, the
approval, intake reject, clarify then answer, a QA fail followed by a pass on retry, retries
exhausted, budget exhausted (before each LLM node and at the QA retry decision), a driver
error on each LLM node, a gitleaks finding, a PR failure, phone labelling, and a crash with `--resume`.

## Real runs

See `docs/agents/runs/`. Each file is the unedited state the runner wrote.

| Run | Issue | Result | Cost |
|---|---|---|---|
| `20261211T160848Z-show-price-history-on-a-listin` | #35 Show price history on a listing (`feature`, `ai-agent`, `backend`) | Escalated at intake: headless `claude -p` returned `is_error: true`, "Failed to authenticate: OAuth session expired and could not be refreshed" (`claude auth status`: `loggedIn: false`). No worktree, branch or PR was created | $0.00, 0 tokens |

To retry after `claude` is logged in on this machine, start a new run on the same Issue:
`uv run --project orchestrator python -m orchestrator run --issue 35 --title "Show price history on a listing" --body "..."`.

## Verified delivery gates

Before a paid run, install the QA image with `python -m orchestrator sandbox-build`, run `npm ci` and `npx playwright install chromium` inside the trusted frontend checkout, and check Docker availability. Use the default Docker sandbox. The host-only debug path is unsuitable for untrusted code.

- A request labeled bug must add only backend/tests/test_regression_ISSUE.py first. The dedicated test must fail an assertion in sandbox PostgreSQL. Infrastructure and import errors do not qualify. The runner commits the regression before requesting a fix, then checks the unchanged SHA256 and a passing test. Unsupported bug types escalate.
- The red_team node runs openapi-drift-auditor and turaq-cost-invariants (including its detector self-test) in the Docker sandbox. It independently runs the existing defensive security, concurrency, cost, API, funnel, open-findings and email rendering tests against isolated PostgreSQL. This is a deterministic regression agent. Its findings are limited to covered cases.
- The browser node starts a temporary Compose project with PostgreSQL on tmpfs and external APIs disabled. Chromium registers a synthetic renter and checks the listing response. Only a pre-authentication screenshot and checksum are retained. Missing prerequisites, a blocked gate or a failed smoke stop publication and DEV deployment. Simulated runs are marked and cannot prove a live delivery.
- The default run has a ceiling of 30 stages plus final escalation and 400,000 reported tokens. Cached input is counted once for Codex. The runner checks at call boundaries. A single in-flight CLI call can exceed the token threshold before usage is returned. Provider USD caps cannot measure subscription charges.
- Private resume files contain operational context. Keep them off Git. The companion runs/traces directory contains a separate allow-listed JSON trace with stage timing, transitions, retries, usage, available model IDs and checksums. It omits request text, transcripts, credentials, raw test output and workstation paths. Review artifacts before sharing them.

### Verification for #167

On Docker Desktop, the seven regression suites passed 76 tests on the merged baseline. The cost checks and self-test passed. The contract audit found 39 unique operations and matching TypeScript declarations. The outbox assertion reproduced the missing delivery span before the change and passed with the identical test after the #166 patch on a temporary checkout. Playwright completed registration and a listing read in a disposable preview. [Pre-authentication screenshot](evidence/167-register.png). No paid model, live phone or remote DEV deployment was used for these checks.
