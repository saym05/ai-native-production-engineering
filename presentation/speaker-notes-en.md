# Speaker notes (English)

The same text is in the PPTX notes pane. Numbers and their sources are in `audit/evidence-register.md`.

## Slide 1. Turaq (title)

0:00 to 0:10 (10 s), Product & Growth. 19 words.

This is Turaq: long-term rentals in Kazakhstan with the full monthly cost in tenge. Product, process, one feature, infrastructure.

## Slide 2. The listed rent is not what a renter pays

0:10 to 0:50 (40 s), Product & Growth. 81 words.

A listing usually shows rent. Utilities, deposit and commission come up on the phone or at the viewing. We think this hurts students and newcomers most. In our interviews, six of ten student renters described costs they learned late, so the evidence is provisional. On OLX we saw no filter for those costs. krisha.kz refused our automated request, so we claim nothing about it. A chat prompt cannot replace this, because it holds no inventory and cannot lock a viewing slot.

## Slide 3. Validation: interviews support the problem, use is not shown yet

0:50 to 1:45 (55 s), Product & Growth. 103 words.

An agent ran the four gstack reviews, and they moved our headline from price alerts to total monthly cost. We wrote kill criteria before any interview. We modelled cost per active user from published cloud prices: about 126 tenge at one thousand users and 8 at one hundred thousand. The price, the share who pay and the acquisition cost are assumptions, so the margin is a calculation and not a result. We have fifteen interview records, confirmed by the team against a seven-city screener; eleven fit the original two cities. The gap is use: no verified external users and no letters of intent.

## Slide 4. Application architecture

1:45 to 2:25 (40 s), Full-Stack & API. 101 words.

The browser loads a React app in Russian, Kazakh or English and calls a FastAPI service through ingress. The types in the web client are generated from the OpenAPI 3.1 contract, and CI fails if either drifts. The API reaches PostgreSQL through PgBouncer. A unique index allows one confirmed booking per slot. Viewings then get reviews from both sides, a sandbox deposit that moves no money, and a price comparison with similar listings. Calls to OpenStreetMap, Telegram, Google and OpenAI go through one client with timeouts, retries and a circuit breaker. They are tested against fakes. Live, only geocoding has worked.

## Slide 5. How every change was built

2:25 to 3:10 (45 s), AI & Agent Systems. 84 words.

Each change started as a labelled Issue. The specs and AGENTS.md tell the agent the boundaries and commands. A bug fix starts with a failing test. CI checks lint, types, tests, browser tests, contract drift, secrets and images before a pull request merges. An AI security audit led to eighteen fixes. Its open High finding, the unsandboxed agents, is now closed for model calls and tests, with a medium risk left. Three accounts have commits on main, and most of them come from one.

## Slide 6. Orchestrator: sandboxed, not yet run with a real model

3:10 to 3:45 (35 s), AI & Agent Systems. 74 words.

The orchestrator follows the course graph: intake, spec, review, dev, QA, deploy to DEV, a human gate, then PROD. Model calls and tests run inside a container with no host files and no open network. The deploy step works on our local cluster: a broken commit was rolled back. But no real model has run through it, and the phone bot has never talked to Telegram. This repository was not built by the orchestrator.

## Slide 7. Demo: compare flats by what they cost

3:45 to 4:45 (60 s), Full-Stack & API. 69 words.

Demo, no login. I choose Almaty, set the monthly total to at most 320 000 tenge and search. First card: rent is 230 000, but you pay 249 000 a month. Third card: the owner did not state utilities, so the price is marked as incomplete and not shown as cheap. Move-in cash for it is 687 500, two and a half times the rent. All listings are invented.

## Slide 8. Drilled on one laptop, public since 17 December

4:45 to 5:25 (40 s), Platform, SRE & Load. 90 words.

The site has been public at turaq.com.kz since today, with a Let's Encrypt certificate. Everything else on this slide was measured on one laptop: the API scales from two to six pods in prod, and PgBouncer sits before one PostgreSQL pod. We killed a pod, restored a backup and rolled back a broken release. The alert names the cause, the endpoint and the deployed commit, but goes to a mock phone. We have no SSL Labs grade yet, and no drill or load test has run against the public server.

## Slide 9. Load test: passes to 10K, unstable at 25K, fails from 50K

5:25 to 6:25 (60 s), Platform, SRE & Load. 119 words.

Seven tiers from one thousand to one hundred thousand users. Little's Law turns 100K users into 833 virtual users. In the final run every tier stayed under 1% errors. Latency fails: p95 is about 1.6 seconds at 25K, 5 at 50K and 11 at 100K. The 25K pass happened once in three runs. The tests found five defects, among them memory exhaustion and database connection exhaustion. At the top tiers the API pods sit at their CPU limit, which we have not yet tested as the cause. The newest code was checked once at 25K and missed, at 2.3 seconds. What we can stand behind is ten thousand users on one laptop. Nothing has been tested in a cloud.
