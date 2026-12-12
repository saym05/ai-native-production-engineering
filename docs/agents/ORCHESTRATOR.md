# Orchestrator

Issue #21. Code: `orchestrator/` (separate uv project, stdlib only at runtime).

The orchestrator is a deterministic state-graph runner. Each node returns an outcome string,
and the next node comes from the edge table `EDGES` in `orchestrator/graph.py`. No model
decides control flow. LLM nodes call headless Claude Code (`claude -p --output-format json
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
    escalate["Escalate to human"]
    deploy_dev["6. Push branch and open PR with evidence"]
    human_gate["Human approval gate"]
    deploy_prod["7. Promote to PROD, human only"]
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
    qa -->|all checks pass| deploy_dev
    deploy_dev -->|PR opened| human_gate
    deploy_dev -->|push or PR failed| escalate
    human_gate -->|human approval| deploy_prod
```

Changes from the graph in requirements 2.3:

- Every LLM node also has a `driver error / budget exhausted` edge to escalation. A failed
  CLI call (auth, crash, timeout) or an empty budget stops the run there, and no later node
  runs on missing output.
- `user_reply -> intake` (user answered): a clarification answered from the phone or the CLI
  goes back through intake before any dev budget is spent.
- `deploy_dev` pushes the branch and opens a PR against `main`. There is no DEV
  cluster yet, so it does not deploy anything, and the PR body says that.
- `human_gate` is a pause. `deploy_prod` runs only after `python -m orchestrator approve <run_id>
  --by <name>`, and all it does is record the approval. The orchestrator never merges.

## Nodes

| Node | What it does | Model call |
|---|---|---|
| intake | Necessity validator. Reads PRD and architecture, returns `approve`, `clarify` (up to 3 questions) or `reject` as JSON | yes, read-only tools |
| user_reply | Posts the rejection or the questions on the Issue (and in Telegram). Status `rejected` or `awaiting_user` | no |
| pm | Creates the isolated worktree `.orchestrator/worktrees/<run_id>` on branch `agent/<issue>-<slug>` from `origin/main`, then has the model update `docs/specs/PRD.md` and `ACCEPTANCE.md`. Commits `docs(spec): ... Refs #n` | yes, edit tools |
| eng_review | Implementation plan: files, route, schema, authz, tests, risks | yes, read-only tools |
| dev | Implements in the worktree and runs the QA command itself. The runner commits `feat: ... Closes #n` | yes, edit tools plus `uv run` |
| qa | `cd backend`: ruff, mypy, pytest, `alembic upgrade head` and `alembic check` (local development database), then an OpenAPI regeneration that must leave `openapi.yaml` unchanged; frontend lint/typecheck/test/build if `frontend/package.json` exists, `gitleaks dir` on every changed file and `gitleaks git` over the branch commits. Fails if dev committed nothing | no |
| deploy_dev | `git push -u origin agent/...` and `gh pr create --base main` with labels `ai-agent,feature` (+ `phone-triggered`). The body carries `Closes #n`, the spec diff, the test report, the gitleaks summary and a per-node cost table | no |
| human_gate | Status `awaiting_human_approval` | no |
| deploy_prod | Records who approved. The merge and the prod deploy stay with a human | no |
| escalate | Status `escalated`. Comments the reason on the Issue | no |

## What the model may run

`ALLOWED_TOOLS` in `orchestrator/config.py`. The dev node may run `uv run` only for ruff, mypy,
pytest, alembic and the contract export, plus `uv sync`, `git status` and `git diff`. The model
and QA subprocesses do not inherit the bot's Telegram token or speech-to-text key.

This is not a sandbox. pytest, alembic, `uv sync` and the `npm` QA steps execute code and
dependencies that the model wrote, with the host user's rights (including `gh` credentials), and
the run budget is per run, not per day. Only allow-list chats you trust, and prefer a throwaway VM
or container for unattended runs. Details: `docs/security/AUDIT.md`.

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

Real runs start with a preflight: `git`, `gh`, `uv`, `claude` and `gitleaks` must resolve, or
the run stops before any Issue is created. Environment overrides: `TURAQ_ORCH_BASE_BRANCH`
(default `main`), `TURAQ_ORCH_DAILY_MAX_USD` (default 10, no new run once today's recorded spend reaches it) and `TURAQ_ORCH_GITLEAKS` (path to the binary when it is not on
`PATH`).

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
