"""Diagram geometry shared by the HTML (SVG) and PPTX builders.

Canvas units are CSS pixels on the 1920x1080 slide.
Nodes: (id, label, sublabel, x, y, w, h, state) with state built | unrun | notbuilt.
  built     exists in the repository and ran (tests, CI or the local cluster)
  unrun     code exists, never exercised against the real thing
  notbuilt  does not exist
Edges: (points, kind, label, label_xy). Points are "id.r|l|t|b" (side midpoints),
"id.t@0.3" (30% along a side) or literal (x, y). kind: main | back | branch | gate.
"""

# Application architecture. Sources: README.md, docs/specs/ARCHITECTURE.md, backend/app,
# infra/k8s (ingress, PgBouncer).
APP = {
    "w": 1728, "h": 520,
    "nodes": [
        ("browser", "Browser", "React 19 + TS, RU KK EN", 0, 200, 250, 90, "built"),
        ("ingress", "ingress-nginx", "TLS, rate limits, headers", 310, 200, 240, 90, "built"),
        ("web", "Web", "static build on nginx", 640, 60, 320, 80, "built"),
        ("api", "API: FastAPI", "JWT, Argon2id, 24 in flight", 640, 190, 320, 110, "built"),
        ("contract", "openapi.yaml 3.1", "generates the TS client", 210, 390, 340, 90, "built"),
        ("pgb", "PgBouncer", "transaction pooling", 1050, 130, 250, 80, "built"),
        ("pg", "PostgreSQL 17", "one booking per slot", 1400, 130, 260, 80, "built"),
        ("worker", "Worker", "sends alerts", 1400, 20, 260, 70, "built"),
        ("rc", "ResilientClient", "timeout, retry, breaker", 1050, 290, 250, 80, "built"),
        ("osm", "OpenStreetMap", "geocoding ran live", 1400, 230, 260, 62, "built"),
        ("tg", "Telegram Bot API", "never run live", 1400, 305, 260, 62, "unrun"),
        ("google", "Google sign-in", "never run live", 1400, 380, 260, 62, "unrun"),
        ("openai", "OpenAI advisor", "never run live", 1400, 455, 260, 62, "unrun"),
        ("otel", "OTel Collector", "traces, metrics, logs", 640, 400, 320, 80, "built"),
        ("graf", "Grafana stack", "Prometheus, Tempo, Loki", 1050, 420, 280, 80, "built"),
    ],
    "edges": [
        (["browser.r", "ingress.l"], "main", "", None),
        (["ingress.r", (595, 245), (595, 100), "web.l"], "main", "", None),
        (["ingress.r", (595, 245), "api.l@0.5"], "main", "", None),
        (["api.r@0.2", (1000, 212), (1000, 170), "pgb.l"], "main", "", None),
        (["pgb.r", "pg.l"], "main", "", None),
        (["pg.t", "worker.b"], "branch", "", None),
        (["api.r@0.8", (1000, 278), (1000, 330), "rc.l"], "main", "", None),
        (["rc.r@0.3", (1350, 314), (1350, 261), "osm.l"], "main", "", None),
        (["rc.r@0.7", (1350, 346), (1350, 336), "tg.l"], "main", "", None),
        (["rc.b@0.8", (1250, 395), (1370, 395), (1370, 411), "google.l"], "main", "", None),
        (["rc.b@0.8", (1250, 395), (1370, 395), (1370, 486), "openai.l"], "main", "", None),
        (["api.b", "otel.t"], "branch", "OTLP", (990, 355)),
        (["otel.r@0.75", (1010, 460), "graf.l"], "branch", "", None),
        (["contract.r", (600, 435), (600, 278), "api.l@0.8"], "branch", "CI fails on drift", (470, 355)),
        (["contract.l", (125, 435), "browser.b"], "branch", "", None),
    ],
}

# Orchestrator graph, from EDGES in orchestrator/graph.py (see docs/agents/ORCHESTRATOR.md).
AGENT_GRAPH = {
    "w": 1728, "h": 420,
    "nodes": [
        ("intake", "Intake", "necessity check", 0, 130, 195, 90, "built"),
        ("pm", "PM & Spec", "agent", 275, 130, 185, 90, "built"),
        ("eng", "Eng review", "agent", 510, 130, 185, 90, "built"),
        ("dev", "Dev agent", "in a sandbox", 745, 130, 195, 90, "built"),
        ("qa", "QA & security", "in a sandbox", 1030, 130, 195, 90, "built"),
        ("deploy", "DEV + PR", "rollback", 1305, 130, 170, 90, "built"),
        ("gate", "Human gate", "approve", 1545, 130, 180, 90, "built"),
        ("prod", "PROD", "same image, fakes only", 1495, 320, 230, 80, "unrun"),
        ("ask", "Ask / push back", "reply returns to intake", 0, 320, 235, 80, "built"),
        ("esc", "Escalate to a human", "errors, budget, retries", 790, 320, 390, 80, "built"),
    ],
    "edges": [
        (["intake.r", "pm.l"], "main", "approve", (235, 160)),
        (["pm.r", "eng.l"], "main", "", None),
        (["eng.r", "dev.l"], "main", "", None),
        (["dev.r", "qa.l"], "main", "", None),
        (["qa.r", "deploy.l"], "main", "pass", (1265, 160)),
        (["deploy.r", "gate.l"], "gate", "", None),
        (["gate.b@0.6", "prod.t@0.7"], "gate", "", None),
        (["qa.t@0.3", (1088, 60), (842, 60), "dev.t"], "back", "fail, retry left (max 2)", (965, 40)),
        (["intake.b", "ask.t@0.43"], "branch", "clarify or reject", (210, 275)),
        (["dev.b", "esc.t@0.13"], "branch", "", None),
        (["qa.b", "esc.t@0.87"], "branch", "budget or retries spent", (1250, 275)),
        (["deploy.b", (1390, 360), "esc.r"], "branch", "", None),
    ],
}

# Infrastructure. Sources: infra/, docs/infra/README.md, docs/infra/alerting.md.
INFRA = {
    "w": 1728, "h": 560,
    "groups": [
        ("cluster", "kind cluster on one Windows laptop", 200, 0, 1170, 420),
        ("missing", "Not built", 1420, 0, 308, 560),
    ],
    "nodes": [
        ("user", "Browser, k6", "same laptop", 0, 70, 160, 80, "built"),
        ("ingress", "ingress-nginx", "self-signed TLS, HSTS", 225, 70, 230, 80, "built"),
        ("web", "web x2", "HPA to 4, probes", 500, 55, 200, 70, "built"),
        ("api", "API x2", "HPA to 6, PDB", 500, 145, 200, 80, "built"),
        ("pgb", "PgBouncer x2", "pooling", 745, 145, 185, 80, "built"),
        ("pg", "PostgreSQL", "one pod", 960, 145, 170, 80, "built"),
        ("worker", "Worker", "sends alerts", 960, 50, 170, 70, "built"),
        ("backup", "Daily backup", "restore drill", 1180, 145, 170, 80, "built"),
        ("lgtm", "otel-lgtm", "OTel, metrics, logs", 500, 300, 230, 80, "built"),
        ("am", "Alertmanager", "4 rules", 760, 300, 170, 80, "built"),
        ("oncall", "On-call helper", "read-only", 960, 300, 170, 80, "built"),
        ("mock", "Mock phone", "not Telegram", 1180, 300, 170, 80, "unrun"),
        ("ci", "GitHub Actions", "tests, drift, gitleaks, Semgrep, Trivy", 200, 460, 420, 80, "built"),
        ("tf", "Terraform code", "validated, never applied", 660, 460, 330, 80, "unrun"),
        ("dns", ".kz domain, public TLS", "no A+ rating", 1440, 50, 268, 80, "notbuilt"),
        ("eks", "EKS and ECR", "no cloud account", 1440, 150, 268, 80, "notbuilt"),
        ("rds", "Managed database", "off-node backups", 1440, 250, 268, 80, "notbuilt"),
        ("waf", "WAF, budget alerts", "code only for alerts", 1440, 350, 268, 80, "notbuilt"),
        ("sec", "Secrets manager", "and OIDC deploy", 1440, 450, 268, 80, "notbuilt"),
    ],
    "edges": [
        (["user.r", "ingress.l"], "main", "", None),
        (["ingress.r", (478, 110), (478, 90), "web.l"], "main", "", None),
        (["ingress.r", (478, 110), (478, 185), "api.l"], "main", "", None),
        (["api.r", "pgb.l"], "main", "", None),
        (["pgb.r", "pg.l"], "main", "", None),
        (["pg.r", "backup.l"], "branch", "", None),
        (["pg.t", "worker.b"], "branch", "", None),
        (["api.b@0.5", "lgtm.t@0.435"], "branch", "", None),
        (["lgtm.r", "am.l"], "branch", "", None),
        (["am.r", "oncall.l"], "branch", "", None),
        (["oncall.r", "mock.l"], "branch", "", None),
    ],
}
