"""Diagram geometry shared by the HTML (SVG) and PPTX builders.

Canvas units are CSS pixels on the 1920x1080 slide. Nodes: (id, label, sublabel, x, y, w, h).
Edges are polylines given as anchor points: "id.r", "id.l", "id.t", "id.b" (box side midpoints),
"id.t@0.3" (30% along the top side), or literal (x, y) tuples.
Every node here comes from final-project-requirements.md and is a REQUIRED target, not a result.
"""

# Reference agent graph, final-project-requirements.md section 2.3
AGENT_GRAPH = {
    "w": 1700, "h": 330,
    "nodes": [
        ("intake", "Intake", "necessity check", 0, 110, 165, 84),
        ("pm", "PM & Spec", "agent", 275, 110, 165, 84),
        ("eng", "Eng review", "architect", 485, 110, 165, 84),
        ("dev", "Dev agent", "isolated branch", 695, 110, 165, 84),
        ("qa", "QA & Security", "tests + E2E", 905, 110, 165, 84),
        ("deploy", "Deploy DEV", "PR evidence", 1210, 110, 165, 84),
        ("prod", "PROD", "promote", 1515, 110, 165, 84),
        ("ask", "Push back", "ask in chat", 0, 250, 165, 72),
        ("esc", "Escalate", "to a human", 905, 250, 165, 72),
    ],
    # (points, label, label_xy, kind) kind: main | back | branch | gate
    "edges": [
        (["intake.r", "pm.l"], "approved", (220, 98), "main"),
        (["pm.r", "eng.l"], "", None, "main"),
        (["eng.r", "dev.l"], "", None, "main"),
        (["dev.r", "qa.l"], "", None, "main"),
        (["qa.r", "deploy.l"], "checks pass", (1140, 98), "main"),
        (["deploy.r", "prod.l"], "human gate", (1445, 98), "gate"),
        (["qa.t@0.35", (962.75, 40), (777.5, 40), "dev.t"], "fail, retry budget left", (870, 28), "back"),
        (["intake.b", "ask.t"], "rejected / unclear", (178, 232), "branch"),
        (["qa.b", "esc.t"], "budget exhausted", (1083, 232), "branch"),
    ],
}

# Required infrastructure target, final-project-requirements.md part 3
INFRA = {
    "w": 1760, "h": 640,
    "groups": [
        ("cluster", "Kubernetes (EKS or approved equivalent)", 640, 0, 620, 440),
        ("ns_prod", "prod namespace", 662, 44, 576, 220),
        ("ns_dev", "dev namespace", 662, 284, 576, 136),
    ],
    "nodes": [
        ("user", "Users", "browser", 0, 120, 170, 72),
        ("phone", "Team phone", "text / voice", 0, 330, 170, 72),
        ("dns", ".kz domain", "app, api, dev, obs", 210, 60, 190, 72),
        ("edge", "Edge + WAF", "TLS, HSTS", 210, 180, 190, 72),
        ("ingress", "Ingress", "routing, rate limits", 440, 120, 170, 72),
        ("fe", "Frontend", "pods", 684, 92, 165, 68),
        ("api", "API", "pods + HPA", 869, 92, 165, 68),
        ("worker", "Worker", "queue jobs", 1054, 92, 165, 68),
        ("pdb", "Probes, limits, PDB", "on every service", 684, 180, 535, 56),
        ("orch", "Agent orchestrator", "run state, budgets", 684, 332, 260, 68),
        ("devapp", "DEV preview", "auto-deployed", 964, 332, 255, 68),
        ("pg", "PostgreSQL", "pooling, backups", 1300, 40, 200, 72),
        ("redis", "Redis / queue", "async jobs", 1300, 150, 200, 72),
        ("ext", "External APIs", "3+, with breakers", 1560, 95, 200, 72),
        ("otel", "OTel Collector", "traces, metrics, logs", 1300, 300, 200, 72),
        ("graf", "Grafana stack", "RED, USE, SLOs", 1560, 300, 200, 72),
        ("oncall", "Alert + AI on-call", "read-only diagnosis", 1560, 430, 200, 72),
        ("ci", "GitHub Actions", "OIDC, no static keys", 210, 540, 200, 72),
        ("reg", "Image registry", "Trivy scan", 450, 540, 200, 72),
        ("iac", "Terraform", "all cloud resources", 690, 540, 200, 72),
        ("secrets", "Secrets manager", "no .env in Git", 930, 540, 200, 72),
    ],
    # (points, kind) kind: req (request path, animated) | tel (telemetry) | ops
    "edges": [
        (["user.r", (190, 156), (190, 96), "dns.l"], "req"),
        (["dns.b", "edge.t"], "req"),
        (["edge.r", (420, 216), (420, 156), "ingress.l"], "req"),
        (["ingress.r", (640, 156), (640, 126), "fe.l"], "ops"),
        (["ingress.r", (650, 156), (650, 70), (951.5, 70), "api.t"], "req"),
        (["api.r", "worker.l"], "ops"),
        (["api.t@0.75", (992.75, 56), (1280, 56), (1280, 76), "pg.l"], "req"),
        (["worker.r", (1270, 126), (1270, 186), "redis.l"], "ops"),
        (["pg.r", (1530, 76), (1530, 131), "ext.l"], "ops"),
        ([(1260, 336), "otel.l"], "tel"),
        (["otel.r", "graf.l"], "tel"),
        (["graf.b", "oncall.t"], "tel"),
        (["oncall.b", (1660, 620), (85, 620), (85, 402)], "tel"),
        (["phone.r", "orch.l"], "ops"),
        (["orch.r", "devapp.l"], "ops"),
        (["ci.r", "reg.l"], "ops"),
        (["reg.t", (550, 470), (814, 470), (814, 440)], "ops"),
    ],
}
