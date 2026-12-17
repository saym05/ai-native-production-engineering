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
    {"role": "Product & Growth", "name": None},
    {"role": "AI & Agent Systems", "name": None},
    {"role": "Full-Stack & API", "name": None},
    {"role": "Platform, SRE & Load", "name": None},
]
NAME_BLANK = "name: fill in"

STATUS_LABEL = {
    "measured": "Measured",
    "calculated": "Calculated",
    "tested": "Tests only",
    "estimate": "Estimate",
    "hypothesis": "Hypothesis",
    "partial": "Partial",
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
        "id": "s1", "section": "product", "seconds": 10, "layout": "title",
        "title": None,
        "shot": "assets/screens/demo-card-flagged.png",
        "shot_caption": "A card from the real app: invented listing, stock photo",
        "ev": ["P1", "D1"],
        "notes": "This is Turaq: long-term rentals in Kazakhstan with the full monthly cost in tenge. Product, process, one feature, infrastructure.",
        "notes_ru": "Это Turaq: долгосрочная аренда в Казахстане с полной стоимостью в месяц в тенге. Продукт, процесс, одна функция, инфраструктура.",
    },
    {
        "id": "s2", "section": "product", "seconds": 40, "layout": "problem",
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
        "notes": "A listing usually shows rent. Utilities, deposit and commission come up on the phone or at the viewing. We think this hurts students and newcomers most. In our interviews, six of ten student renters described costs they learned late, so the evidence is provisional. On OLX we saw no filter for those costs. krisha.kz refused our automated request, so we claim nothing about it. A chat prompt cannot replace this, because it holds no inventory and cannot lock a viewing slot.",
        "notes_ru": "В объявлении обычно видна только арендная плата. Коммуналка, депозит и комиссия всплывают по телефону или на просмотре. Мы считаем, что это сильнее всего бьёт по студентам и приезжим. В наших интервью шесть из десяти студентов-арендаторов узнали о части расходов поздно, так что подтверждение предварительное. На OLX мы не увидели фильтра по этим расходам. krisha.kz не отдала страницы автоматическому запросу, поэтому про неё ничего не утверждаем. Промпт в чат-бот это не заменит: у него нет базы объявлений и он не может забронировать слот.",
    },
    {
        "id": "s3", "section": "product", "seconds": 55, "layout": "scoreboard",
        "title": "Validation: interviews support the problem, use is not shown yet",
        "lead": "15 interview records from the team. No verified external users or revenue yet.",
        "head": ("Course requirement", "Target", "Achieved", "Status"),
        "rows": [
            ("gstack reviews before coding", "4", "4, run by an AI agent", "measured"),
            ("Kill criteria set before any interview", "yes", "5 hypotheses with thresholds", "measured"),
            ("Unit economics at 1K, 10K, 100K", "3 tiers", "Modelled, 3 inputs assumed", "calculated"),
            ("Mom Test interviews with target users", "15", "15; 11 in the original two cities", "partial"),
            ("AI-era demand or payment proofs", "3", "1: anti-wrapper argument", "missing"),
            ("Letters of intent or paid deposits", "3", "0", "missing"),
            ("Real external users", "20", "0 verified", "missing"),
            ("Feedback-to-ship cycles under 24 h", "3", "0", "missing"),
        ],
        "side_title": "Cost per active user, ₸ a month",
        "side": [
            "126 at 1K, 15 at 10K, 8 at 100K, from published Yandex Cloud Kazakhstan prices.",
            "Assumed: 3 000 ₸ per paying lister, 5% pay, 600 ₸ to acquire a user.",
            "Then gross margin is 16%, 90%, 95%. At 1% paying, 1K loses money.",
        ],
        "ev": ["P6", "P7", "P8", "P9", "P10", "P11"],
        "notes": "An agent ran the four gstack reviews, and they moved our headline from price alerts to total monthly cost. We wrote kill criteria before any interview. We modelled cost per active user from published cloud prices: about 126 tenge at one thousand users and 8 at one hundred thousand. The price, the share who pay and the acquisition cost are assumptions, so the margin is a calculation and not a result. We have fifteen interview records, confirmed by the team against a seven-city screener; eleven fit the original two cities. The gap is use: no verified external users and no letters of intent.",
        "notes_ru": "Агент прогнал четыре ревью gstack, после них главным стала полная стоимость в месяц вместо уведомлений о цене. Критерии остановки мы записали до интервью. Стоимость на активного пользователя посчитана по опубликованным ценам облака: около 126 тенге при тысяче пользователей и 8 при ста тысячах. Цена, доля платящих и стоимость привлечения являются допущениями, поэтому маржа это расчёт, а не результат. У нас пятнадцать записей интервью, команда подтвердила их по скринеру на семь городов; одиннадцать подходят под исходные два города. Пробел в использовании: подтверждённых внешних пользователей нет, писем о намерениях нет.",
    },
    {
        "id": "s4", "section": "arch", "seconds": 40, "layout": "architecture",
        "title": "Application architecture",
        "lead": "One OpenAPI contract sits between web and API. Every external call has a timeout, retries and a circuit breaker.",
        "caption": "Four providers: OpenStreetMap, Telegram, Google, OpenAI. Only Nominatim has run live; Overpass answered 502 and the page degraded. The AI advisor is off without a key. Escrow moves no money.",
        "ev": ["A1", "A2", "A3", "A4", "A5"],
        "notes": "The browser loads a React app in Russian, Kazakh or English and calls a FastAPI service through ingress. The types in the web client are generated from the OpenAPI 3.1 contract, and CI fails if either drifts. The API reaches PostgreSQL through PgBouncer. A unique index allows one confirmed booking per slot. Viewings then get reviews from both sides, a sandbox deposit that moves no money, and a price comparison with similar listings. Calls to OpenStreetMap, Telegram, Google and OpenAI go through one client with timeouts, retries and a circuit breaker. They are tested against fakes. Live, only geocoding has worked.",
        "notes_ru": "Браузер загружает React-приложение на русском, казахском или английском и обращается к сервису на FastAPI через ingress. Типы клиента генерируются из контракта OpenAPI 3.1, и CI падает при расхождении. API ходит в PostgreSQL через PgBouncer. Уникальный индекс допускает одну подтверждённую бронь на слот. Дальше отзывы с обеих сторон, депозит-песочница без движения денег и сравнение цены с похожими объявлениями. Вызовы OpenStreetMap, Telegram, Google и OpenAI идут через один клиент с таймаутами, повторами и circuit breaker. Они проверены на заглушках. Вживую сработало только геокодирование.",
    },
    {
        "id": "s5", "section": "arch", "seconds": 45, "layout": "process",
        "title": "How every change was built",
        "lead": "Claude Code sessions did the work: labelled Issue, branch, proof, pull request.",
        "steps": [
            ("1. Issue", "88 Issues, all labelled"),
            ("2. Spec", "PRD, data model, acceptance, OpenAPI 3.1"),
            ("3. Context", "AGENTS.md and 5 ADRs"),
            ("4. Skills", "12 open-source and 3 custom"),
            ("5. Proof", "A bug fix starts with a failing test"),
            ("6. CI gates", "Lint, strict types, tests, E2E, drift, gitleaks, Semgrep, Trivy"),
            ("7. Pull request", "80+ merged, each names an Issue"),
        ],
        "stats": [
            ("257", "backend tests"),
            ("88", "orchestrator tests"),
            ("55 + 14", "web unit and browser tests"),
            ("18 fixed", "audit findings; the open High now Medium"),
        ],
        "skills_line": "Custom skills: turaq-cost-invariants, openapi-drift-auditor, otel-incident-triage.",
        "caption": "Counts as of 2026-12-17. Three GitHub accounts have commits on main; most come from one.",
        "ev": ["B1", "B2", "B3", "B4", "B5", "B6"],
        "notes": "Each change started as a labelled Issue. The specs and AGENTS.md tell the agent the boundaries and commands. A bug fix starts with a failing test. CI checks lint, types, tests, browser tests, contract drift, secrets and images before a pull request merges. An AI security audit led to eighteen fixes. Its open High finding, the unsandboxed agents, is now closed for model calls and tests, with a medium risk left. Three accounts have commits on main, and most of them come from one.",
        "notes_ru": "Каждое изменение начиналось с Issue с метками. Спецификации и AGENTS.md задают агенту границы и команды. Исправление бага начинается с падающего теста. Перед слиянием CI проверяет линт, типы, тесты, браузерные тесты, расхождение контракта, секреты и образы. По итогам ИИ-аудита безопасности сделано восемнадцать исправлений. Открытый риск High, агенты без песочницы, закрыт для вызовов модели и тестов, остался средний. В main есть коммиты с трёх аккаунтов, большинство с одного.",
    },
    {
        "id": "s6", "section": "arch", "seconds": 35, "layout": "orchestrator",
        "title": "Orchestrator: sandboxed, not yet run with a real model",
        "lead": "A deterministic state graph chooses the next step. No model decides control flow.",
        "facts": [
            ("Sandbox", "Model and tests run in a locked-down container; escape attempts blocked.", "measured"),
            ("DEV deploy", "Run by hand: 64 s rollout; a broken commit was rolled back.", "measured"),
            ("PROD gate", "Human approval promotes the DEV image. Never run for real.", "tested"),
            ("Budgets", "3 USD per run, 10 USD per day, 2 QA retries, state saved.", "tested"),
            ("Real model run", "None: no token configured, spend not approved.", "missing"),
            ("Phone", "Telegram bot tested against fakes. No bot token.", "missing"),
        ],
        "ev": ["B7", "B8", "B9", "B10"],
        "notes": "The orchestrator follows the course graph: intake, spec, review, dev, QA, deploy to DEV, a human gate, then PROD. Model calls and tests run inside a container with no host files and no open network. The deploy step works on our local cluster: a broken commit was rolled back. But no real model has run through it, and the phone bot has never talked to Telegram. This repository was not built by the orchestrator.",
        "notes_ru": "Оркестратор повторяет граф курса: intake, спецификация, ревью, разработка, QA, деплой в DEV, ручное подтверждение, затем PROD. Вызовы модели и тесты идут в контейнере без файлов хоста и без открытой сети. Деплой работает на локальном кластере: сломанный коммит откатился. Но настоящая модель через него не проходила, а бот ни разу не связывался с Telegram. Репозиторий построен не оркестратором.",
    },
    {
        "id": "s7", "section": "demo", "seconds": 60, "layout": "demo",
        "title": "Demo: compare flats by what they cost",
        "lead": "City Almaty, monthly total up to 320 000 KZT, lowest first. No login.",
        "lead_status": "demo",
        "steps": [
            ("Search by monthly total", "Rent 230 000 shows as 249 000"),
            ("Unknown utilities", "275 000 is flagged, plus utilities"),
            ("Move-in cash", "Rent 275 000 needs 687 500"),
        ],
        "shot": "assets/screens/demo-search-cards.png",
        "shot_caption": "Screenshot of the real app running locally with invented listings (captured 2026-12-15). It is also the fallback if the live demo fails.",
        "ev": ["D1", "D2"],
        "notes": "Demo, no login. I choose Almaty, set the monthly total to at most 320 000 tenge and search. First card: rent is 230 000, but you pay 249 000 a month. Third card: the owner did not state utilities, so the price is marked as incomplete and not shown as cheap. Move-in cash for it is 687 500, two and a half times the rent. All listings are invented.",
        "notes_ru": "Демо без входа в аккаунт. Выбираю город Almaty, ставлю максимум 320 000 тенге в месяц и ищу. Первая карточка: аренда 230 000, а платить 249 000 в месяц. Третья: хозяин не указал коммуналку, поэтому цена помечена как неполная и не выглядит дешёвой. Для заезда нужно 687 500, это в два с половиной раза больше аренды. Все объявления выдуманные.",
    },
    {
        "id": "s8", "section": "infra", "seconds": 40, "layout": "infra",
        "title": "Drilled on one laptop, public since 17 December",
        "lead": "Drills ran in a local kind cluster. The site is public at turaq.com.kz. Dashed boxes do not exist yet.",
        "proofs": [
            ("70 / 70", "requests answered while an API pod was killed"),
            ("64 s", "DEV rollout; a broken one rolled back by itself"),
            ("20.2 s", "backup, restore and check of 8 tables"),
            ("110 s", "from outage to a mock phone alert"),
            ("~125 600 ₸", "a month to host it in Kazakhstan (estimate)"),
        ],
        "ev": ["I1", "I2", "I3", "I4", "I5", "I6", "I7"],
        "notes": "The site has been public at turaq.com.kz since today, with a Let's Encrypt certificate. Everything else on this slide was measured on one laptop: the API scales from two to six pods in prod, and PgBouncer sits before one PostgreSQL pod. We killed a pod, restored a backup and rolled back a broken release. The alert names the cause, the endpoint and the deployed commit, but goes to a mock phone. We have no SSL Labs grade yet, and no drill or load test has run against the public server.",
        "notes_ru": "С сегодняшнего дня сайт открыт по адресу turaq.com.kz, с сертификатом Let's Encrypt. Остальное на слайде измерено на одном ноутбуке: API в prod масштабируется от двух до шести подов, перед одним подом PostgreSQL стоит PgBouncer. Мы убивали под, восстанавливали бэкап и откатывали сломанный релиз. Алерт называет причину, эндпоинт и задеплоенный коммит, но уходит на имитацию телефона. Оценки SSL Labs пока нет, учения и нагрузочные тесты на публичном сервере не проводились.",
    },
    {
        "id": "s9", "section": "infra", "seconds": 60, "layout": "load",
        "title": "Load test: passes to 10K, unstable at 25K, fails from 50K",
        "lead": "Pass line: at most 5% errors and p95 at most 2 s. One laptop, one run per tier.",
        "tiers": ["1K", "5K", "10K", "25K", "50K", "75K", "100K"],
        "table": [
            ("Virtual users", ["8", "42", "83", "208", "417", "625", "833"]),
            ("Requests / s", ["6.1", "28.9", "58.0", "107.9", "96.4", "89.4", "84.4"]),
            ("p95, ms", ["55", "58", "65", "1 555", "5 119", "8 061", "11 103"]),
            ("Errors", ["0.00%", "0.07%", "0.02%", "0.04%", "0.02%", "0.03%", "0.74%"]),
            ("Verdict", ["pass", "pass", "pass", "pass*", "FAIL", "FAIL", "FAIL"]),
        ],
        "fixes_title": "Errors before and after four fixes, %",
        "fixes": [
            ("5K: password-hash memory", 79.54, 0.00),
            ("10K: search and allocator memory", 13.71, 0.00),
            ("25K: PgBouncer (p95 still failed)", 36.14, 0.05),
            ("50K: admission limit (p95 still fails)", 77.38, 0.31),
        ],
        "shot": "assets/screens/grafana-p95.png",
        "shot_caption": "Grafana p95: flat to 10K, then up to the 10 s cap",
        "footnote": "Table: before the latest features. *25K passed 1 run in 3; newer code missed it (p95 2.3 s). 5K with browsers: LCP p95 896 ms, INP p95 56 ms. Solid: 10K on one laptop. No cloud test.",
        "ev": ["L1", "L2", "L3", "L4", "L5"],
        "notes": "Seven tiers from one thousand to one hundred thousand users. Little's Law turns 100K users into 833 virtual users. In the final run every tier stayed under 1% errors. Latency fails: p95 is about 1.6 seconds at 25K, 5 at 50K and 11 at 100K. The 25K pass happened once in three runs. The tests found five defects, among them memory exhaustion and database connection exhaustion. At the top tiers the API pods sit at their CPU limit, which we have not yet tested as the cause. The newest code was checked once at 25K and missed, at 2.3 seconds. What we can stand behind is ten thousand users on one laptop. Nothing has been tested in a cloud.",
        "notes_ru": "Семь уровней от тысячи до ста тысяч пользователей. По закону Литтла 100K пользователей это 833 виртуальных пользователя. В финальном прогоне на всех уровнях ошибок меньше 1%. Не проходит задержка: p95 около 1,6 секунды на 25K, 5 на 50K и 11 на 100K. 25K прошёл один раз из трёх. Тесты нашли пять дефектов, в том числе нехватку памяти и исчерпание соединений с базой. На верхних уровнях поды API упираются в лимит CPU, но то, что причина в этом, мы не проверяли. Новейший код мы один раз проверили на 25K, и он не уложился: 2,3 секунды. Уверенно мы можем заявить десять тысяч пользователей на одном ноутбуке. В облаке ничего не проверялось.",
    },
]

TOTAL_SECONDS = sum(s["seconds"] for s in SLIDES)
