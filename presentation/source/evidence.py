"""Evidence register and requirements matrix as data.

Run from the repository root:  python presentation/source/evidence.py
Writes presentation/audit/evidence-register.md and requirements-matrix.md and fails
if a slide cites an evidence ID that has no row, or a row points at a missing file.
"""
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
AUDIT = HERE.parent / "audit"
sys.path.insert(0, str(HERE))
import deck_content as C  # noqa: E402

# (id, claim as shown, status, sources, note)
EVIDENCE = [
    ("P1", "Turaq: long-term rentals in Kazakhstan (seven cities) with the full monthly cost in KZT; Track B row 12",
     "measured", ["docs/specs/PRD.md", "README.md"], "Product definition, not market proof."),
    ("P2", "Monthly total = rent + utilities; move-in = monthly total + deposit + commission; unknown utilities flagged",
     "measured", ["backend/app/costs.py", "docs/specs/ACCEPTANCE.md"], "Covered by backend tests."),
    ("P3", "Students and newcomers cannot compare flats because costs appear late",
     "hypothesis", ["docs/product/kill-criteria.md", "docs/product/cusdev-log.md"], "15 interview records; 6 of 10 renter records report late-disclosed costs. Provisional."),
    ("P4", "OLX.kz has no commission, utilities or deposit filter; krisha.kz pages returned HTTP 468; Airbnb monthly is short furnished stays",
     "measured", ["docs/product/competitors.md"], "Public pages read by an agent on 2026-12-11."),
    ("P5", "A chat prompt holds no inventory, cannot lock a slot or send a later alert; idea came from an earlier assignment, no code reused",
     "hypothesis", ["docs/product/anti-wrapper.md", "docs/adr/0001-rentscout-reuse.md"], "Argument, not a demand measurement."),
    ("P6", "Four gstack reviews run by an AI agent before coding",
     "measured", ["docs/product/office-hours.md", "docs/product/ceo-review.md", "docs/product/design-review.md", "docs/product/eng-review.md"], "PR #28."),
    ("P7", "Five kill-criteria hypotheses with thresholds, set before any interview",
     "measured", ["docs/product/kill-criteria.md"], "PR #28."),
    ("P8", "15 interviews, 11 under the original criteria. 20 of 20 verified external participants, 3 with a booking or active alert (15%). 155 visits, 24 sign-up events, 24 detail views and 4 booking events across tab sessions. D7 pending.",
     "partial", ["docs/product/cusdev-log.md", "docs/product/pilot-2026-12-17.md", "docs/product/pilot-2026-12-17.csv", "CHANGELOG.md"], "17 December export. No complete D7 cohort or three timed releases."),
    ("P9", "Demand evidence includes the product argument, 158 archived complaints (3 in the two-year window) and 3 weekly commitments. Two reviewers requested map search.",
     "partial", ["docs/product/anti-wrapper.md", "docs/product/validation/design-partners.md", "docs/product/validation/pain-mining.md", "docs/PROJECT-CHECKPOINT.md"], "One feedback round. No paid conversion measured."),

    ("P10", "Reviews moved the headline to total cost and cut payments, chat and a second city (cities came back on 2026-12-15 after client feedback, #119); unit economics is a model with assumed price, conversion and CAC",
     "calculated", ["docs/product/unit-economics.md", "docs/product/ceo-review.md"], ""),
    ("P11", "Cost per active user 126, 15, 8 KZT at 1K, 10K, 100K; with 3 000 KZT per paying lister, 5% paying, CAC 600 KZT the gross margin is 16%, 90%, 95%",
     "calculated", ["docs/product/unit-economics.md", "docs/product/unit_economics.py"], "Published cloud prices; price, conversion, CAC and cluster shapes are assumptions."),
    ("A1", "React 19 web (RU, KK, EN), ingress-nginx, FastAPI, PgBouncer, PostgreSQL 17, OpenTelemetry to Grafana",
     "measured", ["docs/specs/ARCHITECTURE.md", "infra/k8s/base/api.yaml", "frontend/package.json"], "Kazakh and Russian strings not reviewed by a native speaker."),
    ("A2", "OpenAPI 3.1 contract generated from the API; CI fails on contract or client type drift",
     "measured", ["docs/specs/openapi.yaml", ".github/workflows/ci.yml"], ""),
    ("A3", "At most one confirmed booking per viewing slot",
     "measured", ["docs/adr/0004-booking-lock.md", "backend/app/models.py"], "Partial unique index."),
    ("A4", "External calls have a timeout, retry and circuit breaker; OpenStreetMap, Telegram, Google and OpenAI through one client, password mail (SMTP) by the same rules; Nominatim and Telegram linking worked live, Overpass failed with 502",
     "measured", ["backend/app/integrations/resilience.py", "backend/app/integrations/google.py", "backend/app/integrations/openai.py", "backend/app/integrations/mail.py", "docs/evidence/external-apis/README.md", "docs/evidence/external-apis/osm-live.txt"], "Nominatim and Overpass count as one provider."),
    ("A5", "No Redis or cache; a worker delivers price alerts from an outbox table; one optional AI feature, a rental advisor on a listing and over search results, off without a key",
     "measured", ["backend/app/notifications.py", "backend/app/worker.py", "docs/adr/0005-rental-advisor.md"], ""),
    ("B1", "98 Issues, 92 merged pull requests", "measured", ["AGENTS.md"], "GitHub CLI counts, main at 12d4854, 2026-12-17 23:25."),
    ("B2", "PRD, architecture, data model, acceptance criteria, OpenAPI 3.1, AGENTS.md, 5 ADRs",
     "measured", ["docs/specs/PRD.md", "docs/specs/DATA_MODEL.md", "AGENTS.md", "docs/adr/0003-auth.md"], ""),
    ("B3", "12 open-source and 3 custom skills with recorded use",
     "measured", ["docs/agents/SKILLS_INVENTORY.md", ".agents/skills/turaq-cost-invariants/SKILL.md"], "Some uses are copy and design passes, see the inventory."),
    ("B4", "274 backend, 88 orchestrator, 62 web unit and 14 browser tests passed (438), 1 browser test skipped; CI on main at 12d4854",
     "measured", [".github/workflows/ci.yml", ".github/workflows/e2e.yml"], "pytest, vitest and playwright --list on 2026-12-15; the listed 15th browser test only captures screenshots and is not counted."),
    ("B5", "81 merged pull requests, each naming an Issue; CI: lint, strict types, tests, E2E, drift, gitleaks, Semgrep, Trivy",
     "measured", [".github/workflows/ci.yml", ".github/workflows/containers.yml", ".github/workflows/secret-scan.yml"], "GitHub API, main at 35c664c, 2026-12-17."),
    ("B6", "Audit led to 18 fixes; its High finding R1 is closed for model calls and QA with residual Medium; three accounts contributed commits to main",
     "measured", ["docs/security/AUDIT.md", "docs/security/evidence/sandbox-check.json", "presentation/dev-info.md"], "17 December contribution snapshot in presentation/dev-info.md."),
    ("B7", "Deterministic graph; 3 USD per run, 10 USD per day, 2 QA retries, run state in JSON",
     "tested", ["orchestrator/graph.py", "orchestrator/config.py", "docs/agents/ORCHESTRATOR.md"], "Tested with a fake model."),
    ("B8", "Codex ran QA and pushed a branch for #152. PR #154 recorded a QA retry and a passing DEV smoke test.",
     "measured", ["docs/agents/ORCHESTRATOR.md", "docs/PROJECT-CHECKPOINT.md"], "An operator completed publication of #152 after a timeout."),
    ("B9", "A Telegram text request started a real Codex workflow.",
     "partial", ["orchestrator/telegram_bot.py", "docs/agents/PHONE.md", "docs/PROJECT-CHECKPOINT.md"], "Voice and production promotion unverified."),

    ("B10", "Model and QA run in a container; escape attempts blocked. DEV deploy took 64 s and a broken commit was rolled back, run by hand. PROD promotion tested with fakes only",
     "measured", ["docs/security/evidence/sandbox-check.json", "docs/infra/evidence/deploy-rollback-drill.txt", "orchestrator/tests/test_sandbox_deploy.py"], "Subscription cost per feature unavailable."),
    ("D1", "Title slide: demo listing card from the app, invented listing",
     "demo", ["presentation/assets/screens/demo-card-flagged.png", "presentation/assets/PROVENANCE.md"], "Invented listing in the real local app; stock photograph, not of this flat."),
    ("D2", "turaq.com.kz listing 14 (demonstration): rent 260 000 + utilities 19 000 = 279 000 KZT a month; deposit 260 000, commission 260 000, move-in 799 000 KZT; captured 2026-12-17 23:26",
     "demo", ["presentation/assets/screens/demo-search-cards.png", "backend/app/demo_seed.py"], "Captured 2026-12-15."),
    ("I1", "Local kind cluster: ingress with self-signed TLS, web and API with HPA (prod API 2 to 6), PgBouncer, one PostgreSQL pod",
     "measured", ["docs/infra/README.md", "infra/k8s/overlays/prod/kustomization.yaml", "docs/infra/evidence/ingress-curl.txt"], "One laptop."),
    ("I2", "70 of 70 requests answered while an API pod was killed", "measured", ["docs/infra/chaos-drill.md", "docs/infra/evidence/chaos-pod-kill.txt"], ""),
    ("I3", "Database pod loss: 2 of 51 requests failed after a fix (29 of 51 before)", "measured", ["docs/infra/chaos-drill.md", "docs/infra/evidence/chaos-db-restart.txt"], ""),
    ("I4", "Backup, restore and check of 8 tables in 20.2 s", "measured", ["docs/infra/backup-restore-drill.md"], "Backup stays on the same node."),
    ("I5", "110 s from outage to a message on a mock phone", "measured", ["docs/infra/alerting.md", "docs/infra/evidence/alert-drill.txt"], "Mock service, not Telegram."),
    ("I6", "About 125 600 KZT a month to host in Kazakhstan (estimate); public site at turaq.com.kz with a Let's Encrypt certificate, checked 17 December; no managed database, WAF or secrets manager; Terraform never applied",
     "estimate", ["docs/infra/finops.md", "docs/infra/iac.md", "docs/infra/README.md"], "Published prices exclude actual VPS billing."),
    ("TLS", "SSL Labs awarded turaq.com.kz grade A on 17 December 2026. HTTP redirected to HTTPS.",
     "measured", ["docs/infra/tls-proof.png", "docs/infra/evidence/ssl-labs-2026-12-17.json", "docs/infra/evidence/public-site-2026-12-17.txt"], "Public HSTS absent. Renewal unverified."),
    ("I7", "DEV rollout 64 s; a commit with a failing readiness check was rolled back automatically", "measured",
     ["docs/infra/evidence/deploy-rollback-drill.txt"], "Local cluster, run by hand with the deployer."),
    ("L1", "Seven tiers: virtual users, requests per second, p95, errors", "measured",
     ["docs/load-testing/REPORT.md", "docs/load-testing/results/rerun-2026-12-17/summary.json"], "Run of 17 December, protocol load only. One run per tier, k6 on the same laptop."),
    ("L2", "Virtual users from Little's Law: 10% of users in the peak hour, 300 s session", "calculated", ["docs/load-testing/METHOD.md"], "Assumed traffic, not observed."),
    ("L3", "Errors before and after: 79.54 to 0.00, 13.71 to 0.00, 36.14 to 0.05, 77.38 to 0.31 percent", "measured", ["docs/load-testing/REPORT.md"], "Few repeats; see the report."),
    ("L4", "Chart of k6 p95 per tier, 17 December", "measured", ["presentation/assets/screens/load-p95-2026-12-17.png", "docs/load-testing/results/rerun-2026-12-17/summary.json"], "Log scale."),
    ("L5", "With 2 Chromium users only 1K and 5K pass; at 5K LCP avg 1.04 s, INP avg 76 ms", "measured", ["docs/load-testing/REPORT.md"], "11 page journeys at 5K."),
]

V, P, N, U, M, B = ("VERIFIED", "PARTIALLY VERIFIED", "NOT IMPLEMENTED", "NOT VERIFIED",
                    "MISSING EVIDENCE", "BLOCKED BY EXTERNAL REQUIREMENT")
STATUSES = [V, P, N, U, M, B]

# (id, requirement, status, code, test, issue, pr_commit, doc, blocker, slide)
D = "-"
REQS = {
    "Defense and submission rules (not weighted)": [
        ("R1", "7 minute presentation, strict cutoff", U, D, D, "#26", D, "team-speaking-plan.md", "Planned 6:25; no human rehearsal", "all"),
        ("R2", "Order: Product, Architecture and AI process, one demo, Infrastructure and load", V, "presentation/source/deck_content.py", "build.py lint", "#26", D, "presentation-structure.md", D, "1-9"),
        ("R3", "Demo exactly one feature, no login or CRUD tour", V, "frontend/src", "e2e specs", "#14", "#39 9c83ce2", "demo-script.md", D, "7"),
        ("R4", "Team of 4 with individual contribution and commits by every member", M, D, D, D, D, "audit/missing-materials.md", "Confirm names and individual contributions", "1, 5"),
        ("R5", "Public GitHub repository", V, D, D, "#50", D, D, "Public when checked on 17 December", D),
        ("R6", "Submit repository URL as .txt on Moodle by 17 December 23:59", B, D, D, D, D, "audit/missing-materials.md", "Manual step by the team", D),
        ("R7", "No .env files or secrets in tree and history", V, ".gitignore, .gitleaks.toml", "secret-scan.yml", "#49", "#67 2a88ae0", "docs/security/AUDIT.md", "gitleaks clean on full history; old commits contain local paths with the account name, which are not secrets", D),
        ("R8", "Every change through a labelled Issue; PRs reference it", V, D, D, "all", "all merged PRs", "AGENTS.md", "Every listed Issue is labelled and every merged PR names one; one initial commit predates the rule", "5"),
    ],
    "Part 1: Product (30%)": [
        ("P1", "Track A or B with depth on the core complexity (geo search, no double booking, pricing, review state machine)", P, "backend/app/routers", "backend/tests", "#14, #77", "#31, #83, #88", "docs/specs/PRD.md", "Escrow is a sandbox with no money; pricing is a stated demand rule, not a fitted model; no requested state; price history not in the UI", "1, 4"),
        ("P2", "gstack office-hours, CEO, design and eng reviews committed, with cuts shown", P, D, D, "#8", "#28 454b8f2", "docs/product/*-review.md", "Run by an AI agent without a founder answering; reviews were committed less than a minute before the first backend commit, so 'before code' is not shown", "3"),
        ("P3", "At least 15 Mom Test interviews", P, D, D, "#9, #148", "#32 3cf3a8b", "docs/product/cusdev-log.md", "15 records; 11 pass the original two-city screener; no recordings in the repository", "3"),
        ("P4", "Interview script, log and synthesis files", P, D, D, "#9", "#32 3cf3a8b", "docs/product/cusdev-script.md", "Log and synthesis filled in; some screening answers are retrospective", "3"),
        ("P5", "At least 3 AI-era demand or willingness-to-pay proofs", P, D, D, "#8, #45", "#53 2ffb371", "docs/product/anti-wrapper.md", "Argument, archived complaints and weekly commitments. No payment evidence.", "3"),
        ("P6", "Benchmark 3 competitors: pricing, onboarding, retention, unit economics", P, D, D, "#45", "#53 2ffb371", "docs/product/competitors.md", "Several cells are Unknown (krisha.kz refused automated requests)", "2"),
        ("P7", "Kill or pivot criteria defined up front", V, D, D, "#8", "#28 454b8f2", "docs/product/kill-criteria.md", D, "3"),
        ("P8", "7-day walking skeleton live to real users, features traced to validated pains", P, D, D, D, D, D, "Public on 17 December. Seven days of live use remain unverified.", "3"),
        ("P9", "At least 20 external users or 5 pilot teams", V, D, D, "#148", "#174 (open)", "docs/product/pilot-2026-12-17.md", "20 verified in the 17 December CSV", "3"),
        ("P10", "Instrumented funnel: UTM, signup, core action, day-7 retention", V, "backend/app/funnel.py", "backend/tests", "#46", "#58 27adb21", "docs/product/GROWTH.md", "Tab counts available. No eligible external D7 cohort.", D),
        ("P11", "Unit economics at 1K, 10K, 100K against ARPU, margin and CAC payback", P, D, D, "#45, #91", "#92", "docs/product/unit-economics.md", "Modelled; price, conversion and CAC are assumptions; no revenue", "3"),
        ("P12", "At least one built-in growth loop", V, "frontend/src, backend/app/funnel.py", "frontend and backend tests", "#46", "#58 27adb21", "docs/product/GROWTH.md", "Sharing is available. Attributable conversions unknown.", D),
        ("P13", "3 feedback-to-ship cycles under 24 h, announced in CHANGELOG.md", P, D, D, D, D, "CHANGELOG.md", "Map shipped. Feedback and reply timestamps missing.", "3"),
    ],
    "Part 2: Development (40%)": [
        ("V1", "Versioned specs: PRD, architecture, data model, acceptance criteria", V, D, "acceptance map in ACCEPTANCE.md", "#11", "#30 0147d18", "docs/specs/", D, "5"),
        ("V2", "OpenAPI 3.1 as source of truth, generated typed client, CI fails on drift", V, "backend/scripts/export_openapi.py", "ci.yml drift gates", "#11, #13", "#31 6e02565", "docs/specs/openapi.yaml", "Contract is generated from the API code", "4"),
        ("V3", "Context engineering: AGENTS.md, boundaries, commands, ADRs", V, D, D, "#12", "#34 5d6fcae", "AGENTS.md, docs/adr/", D, "5"),
        ("V4", "Bounded self-verifying loop with hard token or iteration budget", P, "orchestrator/graph.py, config.py", "orchestrator/tests", "#21", "#40 cc64d1f", "docs/agents/ORCHESTRATOR.md", "Coded and unit tested; the repository was built in interactive sessions, not by this loop", "5, 6"),
        ("V5", "At least 10 open-source GitHub skills with source and evidence of use", V, D, D, "#22, #49", "#28 454b8f2", "docs/agents/SKILLS_INVENTORY.md", "Several uses are design and copy passes", "5"),
        ("V6", "2 to 3 custom skills in .agents/skills with workflow and helper scripts", V, ".agents/skills/", "scripts inside the skills", "#22", "#40 cc64d1f", "docs/agents/SKILLS_INVENTORY.md", D, "5"),
        ("V7", "State-persisted graph orchestrator with the required nodes and edges", P, "orchestrator/", "88 tests", "#21, #89", "#40, #90", "docs/agents/ORCHESTRATOR.md", "Codex run documented in #152 and DEV smoke check in #154", "6"),
        ("V8", "Run state and trace with stage timings, tokens and dollar cost", P, "orchestrator/state.py", "orchestrator/tests", "#21", "#40 cc64d1f", "docs/agents/runs/", "PRs #152 and #154 report usage. Subscription cost per run unavailable.", "6"),
        ("V9", "Evidence-rich PRs: spec diff, test report, screenshots, security scan", P, ".github/workflows", D, "all", D, D, "CI results and descriptions on PRs; screenshots and traces not attached to every PR", "5"),
        ("V10", "Phone text or voice to orchestrator to DEV deploy with preview URL and report", P, "orchestrator/telegram_bot.py", "test_telegram_bot.py", "#23, #93", "1afb386, #90, #94", "docs/agents/PHONE.md", "Text request in #152. Local DEV in #154. Voice unverified.", "6"),
        ("V11", "Preserved phone-triggered run logs, Issue, PR and chat screenshots in dev-info.md", P, D, D, "#23", "#152, #154", "dev-info.md", "PR logs available. Chat screenshots withheld.", "6"),
        ("V12", "Outage and SLO alerts to team phones", P, "infra/observability/alerts.yaml", "alert drill", "#25", "#60 219800a", "docs/infra/alerting.md", "Timed drill used a mock. Team reports a separate Telegram alert.", "8"),
        ("V13", "Read-only AI on-call responder attaching a diagnostic packet", P, "scripts/ops/oncall/responder.py", "test_responder.py", "#25, #93", "#60, #94", "docs/infra/evidence/oncall-change-packet.txt", "Packet names cause, endpoint and deployed commit; rule-based; no language model was run", "8"),
        ("V14", "At least 3 real external APIs central to the product", P, "backend/app/integrations/", "fixtures and fakes", "#16", "#31, #88", "docs/evidence/external-apis/README.md", "OpenStreetMap, Telegram and Google integrated; live Nominatim and Telegram linking confirmed. An OpenAI advisor (on a listing and over search results) is off without a key and never run live; password mail over SMTP has only been caught locally", "4"),
        ("V15", "Timeouts, backoff with jitter, circuit breaker, webhook verification, idempotency", V, "backend/app/integrations/resilience.py", "backend/tests", "#16", "#31 6e02565", "AGENTS.md", D, "4"),
        ("V16", "Deterministic mocks in CI, no live network", V, "backend/tests", "ci.yml", "#17", "#31 6e02565", "AGENTS.md", D, "4"),
        ("V17", "Load tiers 1K to 100K on the deployed system, not /healthz", P, "load-testing/k6/", "run-tier.sh", "#24", "#69 41e009f", "docs/load-testing/REPORT.md", "All 7 run on a local cluster; on 17 December p95 fails from 25K; nothing public", "9"),
        ("V18", "Separate configurable user simulation with browser users, personas, think time, Little's Law", P, "load-testing/k6/browser.js, config.js", D, "#24", "#59, #69, #86", "docs/load-testing/METHOD.md", "Browser users ran at all 7 tiers on 17 December on the same laptop as k6; from 10K the host is saturated", "9"),
        ("V19", "Report with per-tier metrics including DB connections, replicas, Web Vitals, cost", P, D, D, "#24", "#69 41e009f", "docs/load-testing/REPORT.md", "DB connections, CPU and Web Vitals reported per tier; Web Vitals rest on 5 to 12 page journeys per tier; cost is 0 spent", "9"),
        ("V20", "Dashboard exports, bottleneck log with fixes and before and after evidence", V, D, D, "#24, #48", "#69 41e009f", "docs/load-testing/REPORT.md", D, "9"),
        ("V21", "Zero-drift gates for OpenAPI, types, migrations and tests", P, ".github/workflows/ci.yml", "alembic check", "#10", "#29 0e736ae", "AGENTS.md", "Nothing checks acceptance criteria against tests; no branch protection", "4, 5"),
        ("V22", "Adversarial red-team QA subagent probing every PR", N, D, D, "#49", "#67 2a88ae0", "docs/security/AUDIT.md", "One audit pass was run; nothing probes each PR", "5"),
        ("V23", "Bug fixes start with a failing test", P, D, "test_audit_regressions.py and bug tests", "#41, #51, #54", "#43, #52, #55", "AGENTS.md", "Rule and regression tests exist; red-first order not proven for every fix", "5"),
        ("V24", "Agent FinOps: tokens, retries, failure rate, dollars per feature", P, "orchestrator/state.py", D, "#49", D, "docs/agents/ORCHESTRATOR.md", "Token and retry counts available. No per-feature dollar billing.", "6"),
        ("V25", "Gates: lint, strict types, dead code, gitleaks, Semgrep, complexity ceiling", P, ".github/workflows/ci.yml, backend/pyproject.toml", "CI", "#10", "#29 0e736ae", "AGENTS.md", "No separate dead-code tool beyond the linter's unused checks; branch protection unavailable", "5"),
    ],
    "Part 3: Infrastructure (30%)": [
        ("I1", "Registered .kz domain with prod, api, dev and obs hosts", P, D, D, D, D, "docs/infra/evidence/public-site-2026-12-17.txt", "turaq.com.kz answers over HTTPS on 17 December; api, dev and obs hosts not verified", "8"),
        ("I2", "Automated public TLS, A or A+ on SSL Labs, proof image", P, "infra/vps/", D, "#19", "#44 8fd2840", "docs/infra/tls-proof.png", "SSL Labs A on 17 December. Automatic renewal unverified.", "8"),
        ("I3", "HTTP to HTTPS redirect and HSTS", P, "infra/kind/ingress-nginx-values.yaml", "curl evidence", "#19", "#44 8fd2840", "docs/infra/evidence/ingress-curl.txt", "Public redirect confirmed. HSTS observed only in kind.", "8"),
        ("I4", "Ingress: routing, rate limits, body caps, security headers, gzip", V, "infra/k8s/base/ingress.yaml", "curl evidence", "#19", "#44 8fd2840", "docs/infra/README.md", "Verified on the local cluster", "8"),
        ("I5", "ECR and EKS or an approved managed equivalent", B, "infra/terraform/aws/", "terraform validate", "#48", "#61 c750256", "docs/infra/iac.md", "Needs a cloud account and budget; kind is not an approved equivalent", "8"),
        ("I6", "Multi-stage non-root pinned images with .dockerignore", V, "backend/Dockerfile, frontend/Dockerfile", "containers.yml", "#18", "#44 8fd2840", "docs/infra/README.md", D, "8"),
        ("I7", "Image scanning in CI blocking critical CVEs", V, ".github/workflows/containers.yml", "Trivy", "#18", "#44 8fd2840", "docs/infra/evidence/trivy-api.txt", D, "5"),
        ("I8", "Helm or Kustomize with separate dev and prod, probes, limits, HPA, PDB", V, "infra/k8s/", "kind evidence", "#19", "#44 8fd2840", "docs/infra/README.md", "Local cluster; startup probes added in #81", "8"),
        ("I9", "Traces, metrics, logs through an OTel stack", V, "backend/app/telemetry.py, infra/k8s/observability/", "telemetry_tests", "#20", "#44 8fd2840", "docs/infra/README.md", "Local LGTM", "4, 8"),
        ("I10", "trace_id from proxy to API, database and external calls", P, "backend/app/telemetry.py", "trace evidence", "#20", "#44 8fd2840", "docs/infra/evidence/otel-trace.txt", "No external-API span captured; no Redis or queue exists", "8"),
        ("I11", "Structured JSON logs with trace_id and user_id, no PII", P, "backend/app/telemetry.py, main.py", "telemetry_tests", "#20", "#44 8fd2840", "docs/infra/evidence/logs-trace-correlation.txt", "Request log carries trace_id but not user_id", "8"),
        ("I12", "Live RED and USE dashboards", P, "infra/observability/dashboards/turaq-red.json", D, "#20", "#60 219800a", "docs/infra/README.md", "RED and DB pool exist; no node USE dashboard", "9"),
        ("I13", "SLO alert rules wired to phone and on-call responder", P, "infra/observability/alerts.yaml", "promtool, drill", "#25", "#60 219800a", "docs/infra/alerting.md", "4 rules, one fired on purpose, mock phone", "8"),
        ("I14", "All cloud infrastructure as code with remote state and plan on PRs", P, "infra/terraform/", "terraform fmt and validate", "#48", "#61 c750256", "docs/infra/iac.md", "Never planned or applied", "8"),
        ("I15", "Zero-downtime CI/CD with automatic rollback", P, "orchestrator/deploy.py", "test_sandbox_deploy.py", "#89", "#90", "docs/infra/evidence/deploy-rollback-drill.txt", "Readiness rollback drilled on the local cluster by hand; no CI deploy pipeline", "8"),
        ("I16", "Managed PostgreSQL with connection pooling", P, "infra/k8s/components/pgbouncer/", "load runs", "#48", "#59 1e08e9e", "docs/load-testing/REPORT.md", "PgBouncer yes; database is one in-cluster pod, not managed", "8, 9"),
        ("I17", "Redis or async queue for heavy and external work", P, "backend/app/worker.py", "backend/tests", "#48", "#84", "docs/specs/ARCHITECTURE.md", "Database outbox with a worker; no broker; geocoding stays in the request", "4"),
        ("I18", "Daily backups and a documented restore drill", P, "infra/k8s/components/backup/", "restore-drill.sh", "#48", "#59 1e08e9e", "docs/infra/backup-restore-drill.md", "Scheduled kind backups stay local. One manual VPS copy verified off-host.", "8"),
        ("I19", "Forward-only migrations as a pre-deploy job", V, "backend/migrations/, infra/k8s/base/migrate-job.yaml", "alembic check", "#19", "#44 8fd2840", "docs/specs/DATA_MODEL.md", D, D),
        ("I20", "Secrets manager or sealed secrets; no secrets in Git or images", P, "scripts/ops/rotate_secrets.py", "secret-scan.yml", "#48", "#61 c750256", "docs/infra/secrets.md", "Kubernetes secrets and rotation only; no secrets manager", "8"),
        ("I21", "Keyless CI cloud authentication with GitHub OIDC", N, "infra/terraform/aws/ci.tf", D, "#48", "#61 c750256", "docs/infra/iac.md", "Role written in Terraform, never created or used", "8"),
        ("I22", "Two failure drills: self-healing, phone alert under 2 minutes, accurate diagnosis", P, "scripts/ops/, infra/kind/chaos-pod-kill.sh", "drill evidence", "#25", "#60 219800a", "docs/infra/chaos-drill.md", "Drills done; alert to a mock phone in 110 s", "8"),
        ("I23", "Blameless postmortem and runbooks for five failure modes", V, D, D, "#25", "#38 c75f925", "docs/infra/postmortem-01.md, RUNBOOKS.md", D, "8"),
        ("I24", "WAF or DDoS protection and billing budget alerts", B, "infra/terraform/aws/", D, "#48", D, "docs/infra/finops.md", "Public domain verified. WAF and billing alerts unverified.", "8"),
        ("I25", "Monthly cost breakdown, idle against peak, with spot options", V, D, D, "#48", "#61 c750256", "docs/infra/finops.md", "Estimates from list prices, AWS and Yandex Cloud Kazakhstan", "8"),
    ],
    "Repository deliverables checklist": [
        ("C1", "Public repository URL with source, .env.example only", V, ".env.example", D, "#50", D, D, D, D),
        ("C2", "Issues and linked PRs finished by the deadline", P, D, D, "all", D, D, "12 PRs open at the 17 December checkpoint before this update", "5"),
        ("C3", "README with overview, live URLs, diagram, quickstart", V, D, D, "#50", "#65 7da681e", "README.md", "Public URL and local setup documented", D),
        ("C4", "AGENTS.md or CLAUDE.md harness", V, D, D, "#12", "#34 5d6fcae", "AGENTS.md", D, "5"),
        ("C5", "docs/product: gstack, interviews, validation, unit economics, CHANGELOG.md", P, D, D, "#8, #9", "#28, #32", "docs/product/", "CHANGELOG.md sits at the root; no completed feedback-to-ship cycle", "3"),
        ("C6", "docs/specs and docs/adr", V, D, D, "#11", "#30 0147d18", "docs/specs/", D, "5"),
        ("C7", "docs/agents: inventory, custom skills, graph and traces, cost per feature log", P, D, D, "#21, #22", "#40 cc64d1f", "docs/agents/", "No cost-per-feature log", "5, 6"),
        ("C8", "docs/load-testing: suite and report for 7 tiers", V, "load-testing/", D, "#24", "#69 41e009f", "docs/load-testing/REPORT.md", "Local results only", "9"),
        ("C9", "infra and docs/infra: IaC, manifests, dashboards, TLS proof, drills, runbooks, FinOps", P, "infra/", D, "#19, #48", "#61 c750256", "docs/infra/", "Public TLS grade A. Additional DNS hosts unverified.", "8"),
        ("C10", "Deck PDF following Part A", V, "presentation/source/", "build.py lint", "#26", D, "presentation/final_presentation.pdf", D, "all"),
        ("C11", "product-info, dev-info, infra-info, at most 3 pages each", V, "presentation/source/md2html.py", "page count check", "#2, #26", D, "presentation/*-info.pdf", D, D),
    ],
}


def cell(x):
    return str(x).replace("|", "\\|")


def md_table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def check():
    ids = [e[0] for e in EVIDENCE]
    assert len(ids) == len(set(ids)), "duplicate evidence id"
    cited = {i for s in C.SLIDES for i in s["ev"]}
    assert cited <= set(ids), f"slides cite unknown evidence: {sorted(cited - set(ids))}"
    missing = [p for e in EVIDENCE for p in e[3] if not (ROOT / p).exists() and not p.endswith(("PROVENANCE.md", "SKILLS_INVENTORY.md"))]
    assert not missing, f"missing evidence files: {missing}"
    for rows in REQS.values():
        for r in rows:
            assert len(r) == 10 and r[2] in STATUSES, r[0]


def register():
    slides = {}
    for n, s in enumerate(C.SLIDES, 1):
        for i in s["ev"]:
            slides.setdefault(i, []).append(str(n))
    rows = [(i, claim, C.STATUS_LABEL[st], "<br>".join(f"`{p}`" for p in src), note or "-", ", ".join(slides.get(i, ["-"])))
            for i, claim, st, src, note in EVIDENCE]
    return ("# Evidence register\n\nEvery number, claim and screenshot in the deck has a row here. "
            "Repository state: main at `177ecaa` plus pull request #94, read on 2026-12-13; rows P1, P10, A4, A5, B1, B4, B5, D1 and D2 rechecked at `289392c` on 2026-12-15. Launch, TLS, load and delivery evidence updated on 17 December against `2f9010c` and the sources in `docs/PROJECT-CHECKPOINT.md`. Generated by `presentation/source/evidence.py`.\n\n"
            "Status words: Measured means a repository artifact records an observed result. Hypothesis, Estimate, "
            "Calculated, Demo data, Missing and Not built mean what the chips on the slides say.\n\n"
            + md_table(["ID", "Claim", "Status", "Source", "Limits", "Slide"], rows) + "\n")


def matrix():
    head = ["ID", "Requirement", "Status", "Code", "Test", "Issue", "PR / commit", "Doc", "Blocker or limit", "Slide"]
    totals = []
    for name, rows in REQS.items():
        c = Counter(r[2] for r in rows)
        totals.append([name, len(rows)] + [c[s] for s in STATUSES])
    out = ["# Requirements matrix", "",
           "Source: `presentation/source/final-project-requirements.md`. Checked against main at `177ecaa` plus pull request #94 on 2026-12-13; rows V14, C2 and C10 rechecked at `289392c` on 2026-12-15. "
           "Launch, TLS, load and delivery evidence updated on 17 December against `2f9010c` and the sources in `docs/PROJECT-CHECKPOINT.md`. Generated by `presentation/source/evidence.py`. Paths under `presentation/` are written without that prefix in the Doc column.", "",
           "- VERIFIED: the artifact was inspected and meets the requirement within the stated limit.",
           "- PARTIALLY VERIFIED: meets part of it.",
           "- NOT IMPLEMENTED: absent or contradicted.",
           "- NOT VERIFIED: claimed or planned, could not be checked.",
           "- MISSING EVIDENCE: nothing found.",
           "- BLOCKED BY EXTERNAL REQUIREMENT: needs money, an account, a person or an action outside the repository.", "",
           "Statuses are this project's own assessment, not a grade. Counts are numbers of rows, not rubric points.", "",
           "## Totals", "", md_table(["Category", "Rows"] + STATUSES, totals), ""]
    for name, rows in REQS.items():
        out += [f"## {name}", "", md_table(head, rows), ""]
    return "\n".join(out), totals


if __name__ == "__main__":
    check()
    (AUDIT / "evidence-register.md").write_text(register(), encoding="utf-8", newline="\n")
    text, totals = matrix()
    (AUDIT / "requirements-matrix.md").write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(EVIDENCE)} evidence rows")
    for t in totals:
        print(t)
