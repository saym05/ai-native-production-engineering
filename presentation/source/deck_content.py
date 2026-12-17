"""Single source of truth for the defense deck.

Every visible string and number for index.html and final_presentation.pptx lives here.
Numbers must have a row in evidence.py (rendered to audit/evidence-register.md); the
"ev" list on each slide names the rows it uses.

Status chips:
  measured    observed result with a repository artifact behind it
  calculated  derived from stated inputs
  tested      covered by automated tests with fakes, never run for real
  estimate    computed from published list prices, nothing bought
  hypothesis  not tested with customers
  missing     required by the course, no evidence
  notbuilt    required or planned, not built
  demo        made-up data created for demonstration
  required    target taken from final-project-requirements.md

After editing run, from the repository root:
  python presentation/source/build.py
  python presentation/source/build_pptx.py
  (cd presentation/source && npm run pdf)
"""

COURSE = "AI-Native Production Engineering"
DECK_TITLE = "Final defense"
PRODUCT_NAME = "Turaq"
VALUE_PROP = "Long-term rentals in Kazakhstan with the full monthly cost in tenge, before you call anyone."
TRACK = "Track B, row 12 (Airbnb), narrowed to long-term rentals"

# FILL IN: team member names. Put a string in "name" and rebuild. Leave None if unknown.
TEAM = [
    {"role": "Speaker 1: Product & validation", "name": None},
    {"role": "Speaker 2: Architecture & AI process", "name": None},
    {"role": "Speaker 3: Demo, infrastructure & load", "name": None},
]
NAME_BLANK = ""

STATUS_LABEL = {
    "measured": "Measured",
    "calculated": "Calculated",
    "tested": "Tests only",
    "estimate": "Estimate",
    "hypothesis": "Hypothesis",
    "partial": "Partial",
    "reported": "Team-reported",
    "missing": "Missing",
    "notbuilt": "Not built",
    "demo": "Demo data",
    "required": "Course target",
}

SECTIONS = {
    "product": "Product",
    "arch": "Architecture & AI process",
    "demo": "Feature demo",
    "infra": "Infrastructure & load",
}

SLIDES = [
    {
        "id": "s1", "section": "product", "seconds": 15, "layout": "title",
        "title": None,
        "shot": "assets/screens/demo-card-flagged.png",
        "shot_caption": "A card from the real app: invented listing, stock photo",
        "ev": ["P1", "D1"],
        "notes": "Good afternoon. We are the Turaq team. Turaq is a long-term rental service for Kazakhstan that shows the full monthly cost of a flat, in tenge, before you call anyone.",
        "notes_ru": "Здороваемся и одной фразой объясняем продукт: Turaq показывает полную стоимость аренды в месяц, в тенге, ещё до звонка хозяину.",
    },
    {
        "id": "s2", "section": "product", "seconds": 55, "layout": "problem",
        "title": "The listed rent is not what a renter pays",
        "lead": "Our hypothesis: students and newcomers cannot compare flats, because utilities, deposit and commission come up later.",
        "lead_status": "hypothesis",
        "formula": [
            ("Monthly total", "rent + utilities", "Unknown utilities are flagged, never counted as zero cost."),
            ("Move-in cost", "monthly total + deposit + commission", "The cash needed on the first day."),
        ],
        "competitors_head": ("Alternative", "What we saw on 2026-12-11"),
        "competitors": [
            ("OLX.kz", "Long-term rental search shows title, price, place, date. No filter for commission, utilities or deposit."),
            ("krisha.kz", "Unknown: listing pages refused our automated request (HTTP 468)."),
            ("Airbnb monthly", "Short furnished stays, paid online. Not a 12-month lease."),
            ("Turaq", "Filters and sorts by monthly total, shows move-in cash, flags unknown utilities."),
        ],
        "prompt_title": "Why a chat prompt is not enough",
        "prompt_text": "A prompt has no listing inventory, cannot lock a viewing slot shared by two renters, and cannot send a price alert next week.",
        "origin": "Origin: the monthly-cost idea came from an earlier rental-comparison assignment. No code was reused (ADR-0001).",
        "ev": ["P2", "P3", "P4", "P5"],
        "notes": "Imagine a student who finds a flat for two hundred and sixty thousand tenge. They call, and then they hear about utilities, a deposit of another month, and an agent's commission of another month. Suddenly they need almost eight hundred thousand to move in. That is the problem. Our target users are students and newcomers, who compare many flats on a tight budget. On OLX we found no filter for these costs. Turaq puts two numbers on every listing: the monthly total, which is rent plus utilities, and the move-in cost, which adds deposit and commission. If the owner hides the utilities, we flag it. We never count it as zero.",
        "notes_ru": "Проблема: в объявлении видна только аренда, а коммуналка, депозит и комиссия всплывают потом. Аудитория: студенты и приезжие. Отличие от OLX: у нас две цифры на каждой карточке, месяц и заезд. Неизвестную коммуналку помечаем и никогда не считаем нулём. Про krisha.kz ничего не утверждаем: страницы объявлений проверить не удалось.",
    },
    {
        "id": "s3", "section": "product", "seconds": 60, "layout": "scoreboard",
        "title": "The team reports 20 external pilot users",
        "lead": "On 17 December, 3 participants had a booking or an active alert. No one had reached day 7.",
        "head": ("Course requirement", "Target", "Achieved", "Status"),
        "rows": [
            ("gstack reviews before coding", "4", "4, run by an AI agent", "measured"),
            ("Kill criteria set before any interview", "yes", "5 hypotheses with thresholds", "measured"),
            ("Unit economics at 1K, 10K, 100K", "3 tiers", "Modelled, 3 inputs assumed", "calculated"),
            ("Mom Test interviews with target users", "15", "15 recorded, 11 in original scope", "reported"),
            ("Demand tests", "3", "Argument, reviews, commitments", "partial"),
            ("Weekly design partners", "3", "3 agreed to weekly feedback", "reported"),
            ("Real external users", "20", "20, confirmed by the team", "reported"),
            ("Feedback-to-ship cycles under 24 h", "3", "Map shipped, timing unverified", "partial"),
        ],
        "side_title": "Cost per active user, ₸ a month",
        "side": [
            "126 at 1K, 15 at 10K, 8 at 100K, from published Yandex Cloud Kazakhstan prices.",
            "Assumed: 3 000 ₸ per paying lister, 5% pay, 600 ₸ to acquire a user.",
            "Then gross margin is 16%, 90%, 95%. At 1% paying, 1K loses money.",
        ],
        "ev": ["P6", "P7", "P8", "P9", "P10", "P11"],
        "notes": "What do we know so far? The team recorded fifteen interviews, ten renters and five landlords. Eleven fit our original criteria, and four landlords were from cities we added later. Six of the ten renters said they learned about some costs late. The team also reports twenty external users in the pilot. Only three of them have booked a viewing or set a price alert, and nobody has reached day seven, so we don't claim retention. These numbers come from our own records and have not been audited by anyone outside the team. The unit economics are a model on published cloud prices. So, that is the problem and where the evidence stands. I'll hand over to Speaker 2 to show how we built it.",
        "notes_ru": "Что знаем: 15 интервью (10 арендаторов, 5 арендодателей), 11 по исходным критериям. 6 из 10 арендаторов узнали о расходах поздно. 20 внешних участников пилота, по данным команды; активных действий только у 3; D7 ещё нет, про удержание ничего не говорим. Данные наши собственные, внешнего аудита не было. Экономика: модель. В конце передаём слово Speaker 2.",
    },
    {
        "id": "s4", "section": "arch", "seconds": 45, "layout": "architecture",
        "title": "Application architecture in local Kubernetes",
        "lead": "One OpenAPI contract sits between web and API. Every external call has a timeout, retries and a circuit breaker.",
        "caption": "Geocoding and Telegram linking worked live. When Overpass returned 502, nearby places became unavailable. The advisor needs a key. Escrow moves no money.",
        "ev": ["A1", "A2", "A3", "A4", "A5"],
        "notes": "Thank you. The architecture is simple on purpose. The front end is React in Russian, Kazakh and English. It talks to a FastAPI backend through one OpenAPI contract: we generate the TypeScript client from it, and CI fails if the two drift apart. Data is in PostgreSQL behind PgBouncer, and a unique index guarantees one confirmed booking per viewing slot. External services, such as OpenStreetMap and Telegram, are called through one client with timeouts, retries and a circuit breaker. So when a map service is down, one block on the page is unavailable and the listing still works.",
        "notes_ru": "Архитектура: React на трёх языках, FastAPI, между ними контракт OpenAPI 3.1, из него генерируется клиент, CI ловит расхождения. PostgreSQL за PgBouncer, уникальный индекс даёт одну бронь на слот. Внешние API идут через один клиент с таймаутами, повторами и circuit breaker: если карта упала, объявление всё равно работает.",
    },
    {
        "id": "s5", "section": "arch", "seconds": 45, "layout": "process",
        "title": "How every change was built",
        "lead": "The team used Claude Code and Codex with labelled issues, branches, tests and pull requests.",
        "steps": [
            ("1. Issue", "98 Issues"),
            ("2. Spec", "PRD, data model, acceptance, OpenAPI 3.1"),
            ("3. Context", "AGENTS.md and 5 ADRs"),
            ("4. Skills", "12 open-source and 3 custom"),
            ("5. Proof", "A bug fix starts with a failing test"),
            ("6. CI gates", "Lint, strict types, tests, E2E, drift, gitleaks, Semgrep, Trivy"),
            ("7. Pull request", "92 merged pull requests"),
        ],
        "stats": [
            ("274", "backend tests"),
            ("88", "orchestrator tests"),
            ("62 + 14", "web unit and browser tests"),
            ("18 fixed", "audit findings; the open High now Medium"),
        ],
        "skills_line": "Custom skills: turaq-cost-invariants, openapi-drift-auditor, otel-incident-triage.",
        "caption": "438 tests passed in CI on main at 12d4854, 17 December; 1 browser test skipped.",
        "ev": ["B1", "B2", "B3", "B4", "B5", "B6"],
        "notes": "We built it AI-natively, with Claude Code and Codex, using four practices. Specification engineering: the PRD, data model and API contract come before the code. Context engineering: AGENTS.md and our decision records tell the agent the boundaries and commands. Loop engineering: a bug fix starts with a failing test, and the agent iterates until it passes. We also wrote three custom skills, for example one that audits API drift. Every change goes through a GitHub Issue, a branch and a pull request, and CI runs lint, types, tests, browser tests and security scans. On main today, four hundred thirty-eight tests pass.",
        "notes_ru": "Четыре практики: Specification (сначала PRD, модель данных, контракт), Context (AGENTS.md и ADR), Loop (сначала падающий тест, потом итерации до зелёного), плюс свои Skills. Процесс: Issue, ветка, PR, CI. На main проходит 438 тестов. Graph Engineering — на следующем слайде.",
    },
    {
        "id": "s6", "section": "arch", "seconds": 40, "layout": "orchestrator",
        "title": "A Telegram request reached Codex and GitHub",
        "lead": "A deterministic state graph chooses the next step. No model decides control flow.",
        "facts": [
            ("Sandbox", "Model and tests run in a locked-down container; escape attempts blocked.", "measured"),
            ("DEV deploy", "Run by hand: 64 s rollout; a broken commit was rolled back.", "measured"),
            ("PROD gate", "Human approval promotes the DEV image. Never run for real.", "tested"),
            ("Budgets", "3 USD per run, 10 USD per day, 2 QA retries, state saved.", "tested"),
            ("Real model run", "Codex passed QA after a retry. The DEV smoke test passed.", "measured"),
            ("Phone", "Telegram text triggered a run. Voice remains unverified.", "partial"),
        ],
        "ev": ["B7", "B8", "B9", "B10"],
        "notes": "The fourth practice is graph engineering. Our orchestrator is a state graph: intake, planning, development in a sandbox, QA, and a human gate before production. Our code decides which step comes next, so the model cannot skip QA or the human gate. We ran it for real once from a Telegram text message: Codex wrote the change and passed QA after a retry, and an operator finished opening the pull request by hand. Voice commands and promotion to production are not verified. That's how we built and verified the application. Speaker 3 will now show you the product and how it behaves under load.",
        "notes_ru": "Graph Engineering: оркестратор — граф состояний, следующий шаг выбирает код, а не модель. Реальный запуск из Telegram: Codex сделал изменение, прошёл QA со второй попытки, PR дооткрыл оператор вручную. Голос и выкладку в прод не заявляем. Передаём слово Speaker 3.",
    },
    {
        "id": "s7", "section": "demo", "seconds": 60, "layout": "demo",
        "title": "Demo: compare flats by what they cost",
        "lead": "Almaty, monthly total up to 320 000 KZT, highest first. No login.",
        "lead_status": "demo",
        "steps": [
            ("Search by budget", "Every card shows the full breakdown"),
            ("Real monthly total", "Rent 260 000 + utilities 19 000 = 279 000"),
            ("Move-in cash", "+ deposit and commission = 799 000"),
        ],
        "shot": "assets/screens/demo-live.png",
        "shot_caption": "Public site turaq.com.kz, captured 17 December. Listings are invented, photos are stock.",
        "ev": ["D1", "D2"],
        "notes": "Thanks. This is our public site, turaq.com.kz. I'll show one thing: what a flat really costs. I choose Almaty, set my budget to three hundred twenty thousand tenge a month, sort from highest, and search. I open the first flat, a one-room apartment. The rent is two hundred sixty thousand. Add nineteen thousand for utilities, and the real monthly total is two hundred seventy-nine. But look at move-in day: a deposit of two hundred sixty, and an agent's commission of another two hundred sixty. To get the keys you need seven hundred ninety-nine thousand tenge, three times the advertised rent. You know that before you make a single call. These listings are demonstration data, and the photos are stock.",
        "notes_ru": "Живое демо, одна функция. Алматы, бюджет 320 000, сортировка «highest first», поиск, открываем первую квартиру. Аренда 260 000 + коммуналка 19 000 = 279 000 в месяц. Депозит 260 000 + комиссия 260 000, итого на заезд 799 000 — в три раза больше аренды. Обязательно сказать: объявления демонстрационные, фото стоковые.",
    },
    {
        "id": "s8", "section": "infra", "seconds": 35, "layout": "infra",
        "title": "Drilled on one laptop, public at turaq.com.kz",
        "lead": "SSL Labs gave the public site grade A on 17 December. The diagrams and drill times describe the local cluster.",
        "proofs": [
            ("70 / 70", "requests answered while an API pod was killed"),
            ("64 s", "DEV rollout; a broken one rolled back by itself"),
            ("20.2 s", "backup, restore and check of 8 tables"),
            ("110 s", "from outage to a mock phone alert"),
            ("438", "automated tests passed in CI on main, 1 skipped"),
        ],
        "ev": ["I1", "I2", "I3", "I4", "I5", "I6", "I7", "TLS"],
        "notes": "What you just saw runs on a VPS with Docker Compose, over HTTPS. We tested the production-shaped setup separately, on Kubernetes on one laptop, with OpenTelemetry for traces, metrics and logs. We killed an API pod and all seventy requests were still answered. A broken release rolled itself back. A backup restored in twenty seconds. We have not run this Kubernetes setup in a cloud.",
        "notes_ru": "Публичный сайт: VPS, Docker Compose, HTTPS. Отдельно на ноутбуке: Kubernetes + OpenTelemetry. Убили под — 70 из 70 запросов прошли; сломанный релиз откатился; бэкап восстановился за 20 секунд. В облаке этот кластер не запускали.",
    },
    {
        "id": "s9", "section": "infra", "seconds": 45, "layout": "load",
        "title": "Load test: passes to 10K, fails from 25K",
        "lead": "17 Dec, one laptop. Pass line: at most 5% errors and p95 at most 2 s.",
        "tiers": ["1K", "5K", "10K", "25K", "50K", "75K", "100K"],
        "table": [
            ("Virtual users", ["8", "42", "83", "208", "417", "625", "833"]),
            ("Requests / s", ["6.1", "29.4", "57.8", "92.8", "76.4", "58.2", "78.5"]),
            ("p95, ms", ["60", "77", "92", "2 496", "6 924", "11 725", "11 103"]),
            ("Errors", ["0.00%", "0.00%", "0.02%", "0.05%", "0.02%", "2.47%", "2.22%"]),
            ("Verdict", ["pass", "pass", "pass", "FAIL", "FAIL", "FAIL", "FAIL"]),
        ],
        "fixes_title": "Errors before and after four fixes, % (12 Dec)",
        "fixes": [
            ("5K: password-hash memory", 79.54, 0.00),
            ("10K: search and allocator memory", 13.71, 0.00),
            ("25K: PgBouncer (p95 still failed)", 36.14, 0.05),
            ("50K: admission limit (p95 still fails)", 77.38, 0.31),
        ],
        "shot": "assets/screens/load-p95-2026-12-17.png",
        "shot_caption": "k6 p95, 17 Dec, log scale",
        "footnote": "With 2 Chromium users on the same laptop only 1K and 5K pass; at 5K LCP avg 1.04 s, INP avg 76 ms (11 page journeys). Solid: 10K on one laptop. No cloud test.",
        "ev": ["L1", "L2", "L3", "L4", "L5"],
        "notes": "Finally, load. We ran all seven tiers, from one thousand to one hundred thousand users. Three pass: up to ten thousand, p95 stays under a hundred milliseconds. Four fail our two-second limit, starting at twenty-five thousand, where the API runs out of CPU. Earlier rounds found real bottlenecks: password hashing exhausted memory at 5K, and fixing it took errors from eighty percent to zero. Our next steps are more CPU, a cloud load test and measuring retention. Turaq does one thing: it tells you what a home will cost before you call. Thank you, we're happy to take your questions.",
        "notes_ru": "Нагрузка: прогнали все семь уровней, проходят три (до 10K, p95 < 100 мс), четыре не проходят, с 25K упираемся в CPU. Пример исправленного узкого места: хеширование паролей на 5K, ошибки с 80% до нуля. Дальше: больше CPU, тест в облаке, замер удержания. Финальная фраза и переход к вопросам. Никогда не говорить, что все семь прошли.",
    },
]

TOTAL_SECONDS = sum(s["seconds"] for s in SLIDES)
