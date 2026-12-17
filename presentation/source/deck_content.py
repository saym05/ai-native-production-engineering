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
NAME_BLANK = ""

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
        "notes": "A listing usually shows rent. Utilities, deposit and commission come up on the phone or at the viewing. We think this hurts students and newcomers most. In our interviews, six of ten student renters described costs they learned late, so the evidence is provisional. On OLX we saw no filter for those costs. We could not verify the listing pages on krisha.kz. We studied archived reviews separately. A chat prompt cannot replace this, because it holds no inventory and cannot lock a viewing slot.",
        "notes_ru": "В объявлении обычно видна только арендная плата. Коммуналка, депозит и комиссия всплывают по телефону или на просмотре. Мы считаем, что это сильнее всего бьёт по студентам и приезжим. В наших интервью шесть из десяти студентов-арендаторов узнали о части расходов поздно, так что подтверждение предварительное. На OLX мы не увидели фильтра по этим расходам. На krisha.kz не удалось проверить страницы объявлений. Отдельно мы изучили архив отзывов. Промпт в чат-бот это не заменит: у него нет базы объявлений и он не может забронировать слот.",
    },
    {
        "id": "s3", "section": "product", "seconds": 55, "layout": "scoreboard",
        "title": "19 of 20 external users joined the pilot",
        "lead": "On 17 December, 3 participants had a booking or an active alert. No one had reached day 7.",
        "head": ("Course requirement", "Target", "Achieved", "Status"),
        "rows": [
            ("gstack reviews before coding", "4", "4, run by an AI agent", "measured"),
            ("Kill criteria set before any interview", "yes", "5 hypotheses with thresholds", "measured"),
            ("Unit economics at 1K, 10K, 100K", "3 tiers", "Modelled, 3 inputs assumed", "calculated"),
            ("Mom Test interviews with target users", "15", "15 recorded, 11 in original scope", "partial"),
            ("Demand tests", "3", "Argument, reviews, commitments", "partial"),
            ("Weekly design partners", "3", "3 agreed to weekly feedback", "measured"),
            ("Real external users", "20", "19 verified", "partial"),
            ("Feedback-to-ship cycles under 24 h", "3", "Map shipped, timing unverified", "partial"),
        ],
        "side_title": "Cost per active user, ₸ a month",
        "side": [
            "126 at 1K, 15 at 10K, 8 at 100K, from published Yandex Cloud Kazakhstan prices.",
            "Assumed: 3 000 ₸ per paying lister, 5% pay, 600 ₸ to acquire a user.",
            "Then gross margin is 16%, 90%, 95%. At 1% paying, 1K loses money.",
        ],
        "ev": ["P6", "P7", "P8", "P9", "P10", "P11"],
        "notes": "We interviewed ten renters and five listers. Eleven met our original criteria. Six renters reported late costs. We reviewed 158 archived complaints, but only three fell within our two-year window. Three people agreed to give weekly feedback. Two requested map search, which is now live. At 18:43 in Almaty on 17 December, we had 19 verified external participants. Three had booked a viewing or subscribed to alerts. Day seven is still ahead. Our cost figures use published cloud prices and assumed conversion rates.",
        "notes_ru": "Мы опросили десять арендаторов и пять арендодателей. Исходным критериям соответствовали одиннадцать человек. Шесть арендаторов узнали о расходах поздно. Из 158 архивных жалоб только три попали в выбранный двухлетний период. Три человека согласились давать обратную связь каждую неделю. Двое попросили поиск по карте, он уже работает. На 18:43 17 декабря по Алматы мы подтвердили 19 участников вне курса. Трое записались на просмотр или подключили уведомления. Для замера D7 пока рано. Экономику рассчитали по тарифам облака с допущениями о конверсии.",
    },
    {
        "id": "s4", "section": "arch", "seconds": 40, "layout": "architecture",
        "title": "Application architecture in local Kubernetes",
        "lead": "One OpenAPI contract sits between web and API. Every external call has a timeout, retries and a circuit breaker.",
        "caption": "Geocoding and Telegram linking worked live. When Overpass returned 502, nearby places became unavailable. The advisor needs a key. Escrow moves no money.",
        "ev": ["A1", "A2", "A3", "A4", "A5"],
        "notes": "The browser loads a React app in Russian, Kazakh or English and calls a FastAPI service through ingress. The types in the web client are generated from the OpenAPI 3.1 contract, and CI fails if either drifts. The API reaches PostgreSQL through PgBouncer. A unique index allows one confirmed booking per slot. Viewings then get reviews from both sides, a sandbox deposit that moves no money, and a price comparison with similar listings. Calls to OpenStreetMap, Telegram, Google and OpenAI go through one client with timeouts, retries and a circuit breaker. They are tested against fakes. Geocoding and Telegram account linking worked live. Price-drop delivery remains unverified.",
        "notes_ru": "Браузер загружает React-приложение на русском, казахском или английском и обращается к сервису на FastAPI через ingress. Типы клиента генерируются из контракта OpenAPI 3.1, и CI падает при расхождении. API ходит в PostgreSQL через PgBouncer. Уникальный индекс допускает одну подтверждённую бронь на слот. Дальше отзывы с обеих сторон, депозит-песочница без движения денег и сравнение цены с похожими объявлениями. Вызовы OpenStreetMap, Telegram, Google и OpenAI идут через один клиент с таймаутами, повторами и circuit breaker. Они проверены на заглушках. Вживую проверили геокодирование и привязку Telegram. Доставку сообщения при снижении цены ещё нужно проверить.",
    },
    {
        "id": "s5", "section": "arch", "seconds": 45, "layout": "process",
        "title": "How every change was built",
        "lead": "The team used Claude Code and Codex with labelled issues, branches, tests and pull requests.",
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
            ("259", "backend tests"),
            ("88", "orchestrator tests"),
            ("55 + 14", "web unit and browser tests"),
            ("18 fixed", "audit findings; the open High now Medium"),
        ],
        "skills_line": "Custom skills: turaq-cost-invariants, openapi-drift-auditor, otel-incident-triage.",
        "caption": "Tests counted 15 December. GitHub snapshot on 17 December showed commits from three accounts.",
        "ev": ["B1", "B2", "B3", "B4", "B5", "B6"],
        "notes": "Each change started as a labelled Issue. The specs and AGENTS.md tell the agent the boundaries and commands. A bug fix starts with a failing test. CI checks lint, types, tests, browser tests, contract drift, secrets and images before a pull request merges. An AI security audit led to eighteen fixes. Its open High finding, the unsandboxed agents, is now closed for model calls and tests, with a medium risk left. Three accounts have commits on main, and most of them come from one.",
        "notes_ru": "Каждое изменение начиналось с Issue с метками. Спецификации и AGENTS.md задают агенту границы и команды. Исправление бага начинается с падающего теста. Перед слиянием CI проверяет линт, типы, тесты, браузерные тесты, расхождение контракта, секреты и образы. По итогам ИИ-аудита безопасности сделано восемнадцать исправлений. Открытый риск High, агенты без песочницы, закрыт для вызовов модели и тестов, остался средний. В main есть коммиты с трёх аккаунтов, большинство с одного.",
    },
    {
        "id": "s6", "section": "arch", "seconds": 35, "layout": "orchestrator",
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
        "notes": "A Telegram text request started the Codex workflow. In PR 152, QA passed after a retry and the branch reached GitHub. The CLI timed out, so an operator opened the pull request. PR 154 records a passing DEV smoke test. We also tested rollback on our local cluster. Voice commands and production promotion remain unverified.",
        "notes_ru": "Текстовая команда в Telegram запустила Codex. В PR 152 проверка прошла после повторной попытки. Ветка попала на GitHub, но при открытии PR истёк тайм-аут, и оператор завершил публикацию вручную. В PR 154 зафиксирована успешная проверка DEV. Откат проверили на локальном кластере. Голосовые команды и перенос в прод ещё предстоит подтвердить.",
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
        "title": "Drilled on one laptop, public at turaq.com.kz",
        "lead": "SSL Labs gave the public site grade A on 17 December. The diagrams and drill times describe the local cluster.",
        "proofs": [
            ("70 / 70", "requests answered while an API pod was killed"),
            ("64 s", "DEV rollout; a broken one rolled back by itself"),
            ("20.2 s", "backup, restore and check of 8 tables"),
            ("110 s", "from outage to a mock phone alert"),
            ("~125 600 ₸", "a month to host it in Kazakhstan (estimate)"),
        ],
        "ev": ["I1", "I2", "I3", "I4", "I5", "I6", "I7", "TLS"],
        "notes": "On 17 December SSL Labs gave turaq.com.kz grade A. The VPS uses Docker Compose. Our local kind cluster let us test failure recovery. All 70 requests succeeded during a pod failure. The backup drill took 20.2 seconds. A simulated phone received an alert in 110 seconds. The monthly hosting figure is a cloud estimate. The VPS bill and managed deployment remain unverified.",
        "notes_ru": "17 декабря SSL Labs присвоил сайту turaq.com.kz оценку A. На VPS работает Docker Compose. Отказоустойчивость проверили в локальном кластере kind. Во время сбоя пода прошли все 70 запросов. Проверка резервного копирования и восстановления заняла 20,2 секунды. Тестовый приёмник получил предупреждение через 110 секунд. Стоимость облака расчётная. Фактический счёт за VPS и запуск управляемого кластера пока не подтверждены.",
    },
    {
        "id": "s9", "section": "infra", "seconds": 60, "layout": "load",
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
        "notes": "Seven tiers from one thousand to one hundred thousand users, rerun on 17 December on the current code. Little's Law turns 100K users into 833 virtual users. Up to 10K, p95 stays under 100 milliseconds. 25K misses the two-second limit at 2.5 seconds, and from 50K p95 is 7 to 12 seconds, with errors at or below 2.5%. From 25K the API pods sit at their CPU limit, with the autoscaler already at its maximum. With two real browsers on the same laptop, only 1K and 5K pass. Earlier runs found five defects, among them memory and database connection exhaustion. What we can stand behind is ten thousand users on one laptop. Nothing has been load tested in a cloud.",
        "notes_ru": "Семь уровней от тысячи до ста тысяч пользователей, заново прогнаны 17 декабря на текущем коде. По закону Литтла 100K пользователей это 833 виртуальных пользователя. До 10K p95 меньше 100 миллисекунд. 25K не укладывается в две секунды: 2,5 секунды, а с 50K p95 от 7 до 12 секунд при ошибках не выше 2,5%. С 25K поды API упираются в лимит CPU, а автоскейлер уже на максимуме. С двумя настоящими браузерами на том же ноутбуке проходят только 1K и 5K. Прежние прогоны нашли пять дефектов, в том числе нехватку памяти и исчерпание соединений с базой. Уверенно мы можем заявить десять тысяч пользователей на одном ноутбуке. В облаке нагрузка не проверялась.",
    },
]

TOTAL_SECONDS = sum(s["seconds"] for s in SLIDES)
