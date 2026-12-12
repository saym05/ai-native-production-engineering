# Speaker notes (English)

The same text is in the PPTX notes pane. Numbers and their sources are in `audit/evidence-register.md`.

## Slide 1. Turaq (title)

0:00 to 0:10 (10 s), Product & Growth. 19 words.

This is Turaq: long-term rentals in Almaty with the full monthly cost in tenge. Product, process, one feature, infrastructure.

## Slide 2. The listed rent is not what a renter pays

0:10 to 0:50 (40 s), Product & Growth. 73 words.

A listing usually shows rent. Utilities, deposit and commission come up on the phone or at the viewing. We think this hurts students and newcomers most, but that is a hypothesis: we have not interviewed anyone. On OLX we saw no filter for those costs. krisha.kz refused our automated request, so we claim nothing about it. A chat prompt cannot replace this, because it holds no inventory and cannot lock a viewing slot.

## Slide 3. Validation: documents are ready, interviews are not done

0:50 to 1:45 (55 s), Product & Growth. 77 words.

Before writing code an agent ran the four gstack reviews. They moved our headline from price alerts to total monthly cost and cut payments, chat and dynamic pricing. We wrote kill criteria and an interview script. Then comes the gap: zero of fifteen interviews, zero users, zero letters of intent. Of the demand proofs we have one, a written argument against the chat prompt, and it does not show demand. Treat every market statement as a hypothesis.

## Slide 4. Application architecture

1:45 to 2:25 (40 s), Full-Stack & API. 75 words.

The browser loads a React app in Russian, Kazakh or English and calls a FastAPI service through ingress. The types in the web client are generated from the OpenAPI 3.1 contract, and CI fails if either drifts. The API reaches PostgreSQL through PgBouncer. A unique index allows one confirmed booking per slot. Calls to OpenStreetMap and Telegram go through one client with timeouts, retries and a circuit breaker. We tested those against fakes, never live.

## Slide 5. How every change was built

2:25 to 3:10 (45 s), AI & Agent Systems. 71 words.

Each change started as a labelled Issue. The specs and AGENTS.md tell the agent the boundaries and commands. A bug fix starts with a failing test. CI checks lint, types, tests, browser tests, contract drift, secrets and images before a pull request merges. An AI security audit led to eighteen fixes and left one High risk open. All commits come from one account, which we have to explain as a team.

## Slide 6. Orchestrator: coded and tested, not yet run for real

3:10 to 3:45 (35 s), AI & Agent Systems. 71 words.

The orchestrator is the graph the course asks for: intake, spec, engineering review, dev, QA, then a human gate. All edges are covered by tests with a fake model. The one real run stopped at intake because the login had expired, so it cost nothing and built nothing. The phone bot has never talked to Telegram. The repository was not built by this orchestrator, and we do not claim it was.

## Slide 7. Demo: compare flats by what they cost

3:45 to 4:45 (60 s), Full-Stack & API. 70 words.

Demo, no login. I choose district Almaly, set the monthly total to at most 320 000 tenge and search. First card: rent is 165 000, but you pay 190 000 a month. Second card: the owner did not state utilities, so the price is marked as incomplete and not shown as cheap. Move-in cash for it is 562 500, two and a half times the rent. All listings are invented.

## Slide 8. Production-shaped on one laptop, not in the cloud

4:45 to 5:25 (40 s), Platform, SRE & Load. 73 words.

This runs on one laptop. Ingress terminates TLS with a self-signed certificate, the API autoscales between two and six pods in prod, and PgBouncer sits in front of one PostgreSQL pod. We killed pods, restored a backup and fired an alert to a mock phone in 110 seconds. There is no domain, no public certificate, no cloud cluster, and the Terraform was never applied. The cloud cost is an estimate from list prices.

## Slide 9. Load test: errors under 1%, latency fails from 50K

5:25 to 6:25 (60 s), Platform, SRE & Load. 110 words.

Seven tiers from one thousand to one hundred thousand users. Little's Law turns 100K users into 833 virtual users. In the final run every tier stayed under 1% errors. Latency fails: p95 is about 1.6 seconds at 25K, 5 at 50K and 11 at 100K. The 25K pass happened once in three runs. The tests found five defects, among them memory exhaustion and database connection exhaustion. At the top tiers the API pods sit at their CPU limit, which we have not yet tested as the cause. Sampling one trace in ten later raised throughput at 50K by about 10% and cut p95 by about 15%, still over the limit.
