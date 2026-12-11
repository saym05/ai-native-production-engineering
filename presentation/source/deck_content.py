"""Single source of truth for the defense deck.

Every visible string and number for index.html and final_presentation.pptx lives here.

Evidence status values (shown as chips on every slide):
  measured   - observed result with a repo artifact behind it
  calculated - derived from measured inputs, formula shown
  planned    - designed or scheduled, not yet running
  missing    - no evidence in the repository yet
  required   - a target taken from final-project-requirements.md (not a result)

Rule: a value may only be changed from "missing" after the matching row in
audit/evidence-register.md points at a real file, Issue, PR, log or screenshot.
"""

COURSE = "AI-Native Production Engineering"
DECK_TITLE = "Final Defense"
PRODUCT_NAME = None          # fill from repo README; None renders as "Product name pending"
VALUE_PROP = None            # one sentence, from docs/specs/PRD.md
TEAM = [                     # fill names only from verified team list
    {"role": "Product & Growth", "name": None},
    {"role": "AI & Agent Systems", "name": None},
    {"role": "Full-Stack & API", "name": None},
    {"role": "Platform, SRE & Load", "name": None},
]

SECTIONS = {
    "product": "Product",
    "arch": "Architecture & AI process",
    "demo": "Feature demo",
    "infra": "Infrastructure & load",
}

SLIDES = [
    {
        "id": "s1", "section": "product", "seconds": 10, "layout": "title",
        "title": None,  # uses PRODUCT_NAME
        "lead": None,   # uses VALUE_PROP
        "visual_slot": "Real product screenshot (main screen)",
        "notes": "Name the product and the one problem it solves. Introduce the four speakers by role. No background story here.",
    },
    {
        "id": "s2", "section": "product", "seconds": 38, "layout": "problem",
        "title": "Who has the problem, and why a prompt is not enough",
        "lead": "This slide states the origin of the idea, the target customer and the gap we chose to attack.",
        "checklist": [
            ("Origin of the idea", "missing"),
            ("Target customer (ICP)", "missing"),
            ("Specific problem, in the customer's words", "missing"),
            ("Track and reference product", "missing"),
            ("Gap vs 3 benchmarked competitors", "missing"),
            ("Anti-wrapper proof: why ChatGPT in 30 s cannot do it", "missing"),
        ],
        "tracks": [
            ("Track A (preferred)", "A verified-revenue product from TrustMRR, rebuilt as a vertical, Kazakhstan/CIS, or AI-native competitor."),
            ("Track B", "One of 20 listed 1M+ user categories, built as a deep vertical slice that tackles its core domain complexity."),
        ],
        "notes": "One sentence each: where the idea came from, who the customer is, what they do today, and what the incumbent misses. End on the anti-wrapper argument.",
    },
    {
        "id": "s3", "section": "product", "seconds": 58, "layout": "scoreboard",
        "title": "Validation: what we required against what we achieved",
        "lead": "Left column is the course requirement. Right column fills only from committed evidence.",
        "rows": [
            ("Mom Test interviews with real ICP users", ">= 15", None, "docs/product/cusdev-log.md"),
            ("gstack reviews run before coding", "4", None, "docs/product/*-review.md"),
            ("AI-era demand / WTP methods", ">= 3", None, "docs/product/"),
            ("Real external users (or pilot teams)", ">= 20 (5)", None, "analytics export"),
            ("Feedback-to-ship cycles under 24 h", ">= 3", None, "CHANGELOG.md + PRs"),
            ("Unit economics at 1K / 10K / 100K", "3 tiers", None, "docs/product/unit-economics.md"),
        ],
        "notes": "Read the achieved column only. If a number is below the requirement, say so and say why. Name one assumption the interviews killed and the spec change it caused.",
    },
    {
        "id": "s4", "section": "arch", "seconds": 38, "layout": "architecture",
        "title": "Application architecture",
        "lead": "Only components that exist in the repository will be drawn here. Deployment is on slide 8.",
        "visual_slot": "Architecture diagram (SVG) built from docs/specs/ARCHITECTURE.md",
        "checklist": [
            ("Frontend", "missing"), ("Backend / API", "missing"),
            ("OpenAPI 3.1 contract, CI drift check", "missing"), ("Authentication", "missing"),
            ("Database + migrations", "missing"), ("Cache", "missing"),
            ("Queue / async worker", "missing"), ("3+ external APIs, resilient", "missing"),
            ("AI services", "missing"),
        ],
        "notes": "Follow one request from the browser to the database and back. Point at the OpenAPI contract as the boundary between frontend and backend.",
    },
    {
        "id": "s5", "section": "arch", "seconds": 52, "layout": "pipeline",
        "title": "How a change moves from request to production",
        "lead": "The graph below is the reference graph from the course brief. The implemented graph replaces it once run logs are in the repo.",
        "pillars": [
            ("Specification", "PRD, ARCHITECTURE, DATA_MODEL, openapi.yaml in docs/specs/"),
            ("Context", "AGENTS.md / CLAUDE.md, conventions, ADRs in docs/adr/"),
            ("Loop", "Goal, implement, prove (lint, types, tests, E2E), guardrails, hard budget"),
            ("Graph", "Explicit nodes, conditional edges, retries, persisted run state"),
        ],
        "graph_status": "required",
        "notes": "Walk the graph left to right once. Stop on the QA edge: say the retry budget and what happens when it runs out. Then show the cost of one real run.",
    },
    {
        "id": "s6", "section": "arch", "seconds": 38, "layout": "skills",
        "title": "Skills, quality gates and phone-to-DEV delivery",
        "lead": "A text or voice message from a phone must become a labeled Issue, a tested PR and a live DEV preview.",
        "counts": [
            ("Open-source GitHub skills in use", ">= 10", None),
            ("Custom team skills", "2-3", None),
            ("External APIs with resilience", ">= 3", None),
        ],
        "phone_flow": ["Phone message", "Necessity check", "PM spec", "Dev branch", "QA + E2E", "DEV deploy + reply"],
        "notes": "Show one real phone screenshot and the PR it produced. Give the run time, test count and token cost from the run log.",
    },
    {
        "id": "s7", "section": "demo", "seconds": 58, "layout": "demo",
        "title": "Feature demo",
        "lead": "One feature only, chosen from the interview synthesis. No login, no CRUD pages.",
        "demo_rows": [
            ("Feature", "Pending: pick from docs/product/cusdev-synthesis.md top pain"),
            ("Start state", "Pending"),
            ("Steps (max 4)", "Pending"),
            ("Expected result", "Pending"),
            ("Why it matters", "Pending: quote the validated pain"),
            ("Backup", "Screenshots + short recording, captured from the real app"),
        ],
        "notes": "Say what the user is trying to do, do it, show the result, stop. If the live demo fails, switch to the backup recording without apologising for more than one sentence.",
    },
    {
        "id": "s8", "section": "infra", "seconds": 42, "layout": "infra",
        "title": "Production infrastructure",
        "lead": "Required target from the course brief. Each box turns solid only when its proof is in docs/infra/.",
        "notes": "Trace one request: domain, TLS, ingress, pod, database. Then the telemetry path to the dashboard and the phone alert.",
    },
    {
        "id": "s9", "section": "infra", "seconds": 64, "layout": "load",
        "title": "Load tests: 1K to 100K users",
        "lead": "Target users are not concurrent sessions. Little's Law converts one to the other.",
        "tiers": ["1K", "5K", "10K", "25K", "50K", "75K", "100K"],
        "metrics": [
            "Concurrent VUs (browser + protocol)",
            "Achieved RPS",
            "API p95 latency",
            "LCP under load",
            "Error rate",
            "Pod replicas (HPA)",
        ],
        "bottleneck": {"name": None, "before": None, "after": None, "fix": None},
        "notes": "Explain the conversion once: concurrent users = arrival rate x session time. Show where the system first degraded, the fix, and the before/after number. Close with the strongest verified result.",
    },
]

TOTAL_SECONDS = sum(s["seconds"] for s in SLIDES)
