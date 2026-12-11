---
name: otel-incident-triage
description: Read-only first responder for Turaq API incidents. Given an API log file and optionally Prometheus and Tempo base URLs, it groups errors by exception and route, computes per-route status mix and p95 latency from the JSON access logs, queries 5xx rate, p95 and down targets from Prometheus, lists error traces from Tempo, and attaches recent git commits. The output is a markdown diagnosis packet (suspected root cause, affected endpoint, recommended rollback or fix). Use when prod or dev returns 5xx, breaches the p95 SLO, readiness fails, or a phone alert fires and someone asks "what broke".
---

# OTel incident triage (AI on-call, read-only)

Requirements 2.4 ask for an AI-assisted on-call responder with strictly read-only access to
logs, traces, metrics and recent deploys. This skill is that responder's procedure and tool.

## When to trigger

- An alert: API 5xx ratio above 1% for 5 minutes, p95 above the SLO, `/readyz` returning 503,
  or a pod crash loop.
- A user report like "search is down" or "booking returns 500".
- After a deploy, as a smoke check against the previous window.

Do not use it to change anything. It has no write path, so mitigation stays with a human.

## Inputs

| Input | Where it comes from |
|---|---|
| `--logs FILE` | `kubectl logs deploy/api --since=30m > api.log`, or a local uvicorn log. JSON lines from `app/telemetry.py` (`level`, `route`, `status`, `duration_ms`, `trace_id`, `exc_type`) and uvicorn tracebacks are both parsed |
| `--prometheus URL` | Prometheus or Mimir base URL behind the OTel Collector |
| `--tempo URL` | Tempo base URL (TraceQL search `{ status = error }`) |
| `--since 30m` | Window for metrics, traces and git |
| `--repo .` | Repository for `git log` and `git show --stat` |

## Workflow

1. Collect the logs for the window (read-only `kubectl logs`, or the file the alert attached).
2. Run, from the repository root:
   `python .agents/skills/otel-incident-triage/triage.py --logs api.log --prometheus $PROM --tempo $TEMPO --since 30m --out packet.md`
3. Read the Summary. The suspected cause is the top exception, matched against a hint table
   (for example `OperationalError` means the database is unreachable or rejecting connections).
   The affected endpoint is the route with the most 5xx in the access logs.
4. Cross-check with what the packet cannot know: was there a deploy (`Recent deploys`), a
   config or secret change, or an external API outage (`ExternalUnavailable` / circuit breaker
   open)?
5. Attach `packet.md` to the alert (Telegram or the incident issue) and recommend one action:
   roll back (`kubectl rollout undo deploy/api`), revert the commit, or fix the config.
   A human executes it.
6. After recovery, open an Issue labelled `bug` and `observability` with the packet. The TDD
   loop then starts with a failing regression test.

## Checklist

- [ ] Packet generated, and every section shows data or an explicit "unreachable" or "not
      supplied" line
- [ ] Root cause stated with evidence (exception count, route, trace id), or marked unknown
- [ ] Recent deploys checked against the incident start
- [ ] Recommended action is reversible and named, and no action was executed by the agent
- [ ] Follow-up Issue opened with the packet attached

## Helper

`triage.py`: standard library only. It makes HTTP GETs with a 5-second timeout and runs
`git log` and `git show --stat`. Unreachable sources do not fail the run. The packet goes to
stdout and to `--out`.
