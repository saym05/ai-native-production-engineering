# Turaq: complete defense speech

| Speaker | Slides | Section | Speaking time |
|---|---|---|---|
| Speaker 1 | 1 to 3 | Product, problem and validation | 2:10 |
| Speaker 2 | 4 to 6 | Architecture and AI-native development | 2:10 |
| Speaker 3 | 7 to 9 | Demo, infrastructure and results | 2:20 |
| **Total** | 9 slides | plus 20 s for handoffs | **6:40** + 0:20 = **7:00** |


## Speaker 1: Product, problem and validation

### Slide 1. Turaq  (0:00 to 0:15, 15 s)

Good afternoon. We are the Turaq team. Turaq is a long-term rental service for Kazakhstan that shows the full monthly cost of a flat, in tenge, before you call anyone.

*Advance: Click once when you finish the sentence. Next: Go straight into the problem. No pause.*

### Slide 2. The listed rent is not what a renter pays  (0:15 to 1:10, 55 s)

Imagine a student who finds a flat for two hundred and sixty thousand tenge. They call, and then they hear about utilities, a deposit of another month, and an agent's commission of another month. Suddenly they need almost eight hundred thousand to move in. That is the problem. Our target users are students and newcomers, who compare many flats on a tight budget. On OLX we found no filter for these costs. Turaq puts two numbers on every listing: the monthly total, which is rent plus utilities, and the move-in cost, which adds deposit and commission. If the owner hides the utilities, we flag it. We never count it as zero.

*Advance: Click after "We never count it as zero." Next: "What do we know so far?" opens the next slide.*

### Slide 3. The team reports 20 external pilot users  (1:10 to 2:10, 60 s)

What do we know so far? The team recorded fifteen interviews, ten renters and five landlords. Eleven fit our original criteria, and four landlords were from cities we added later. Six of the ten renters said they learned about some costs late. The team also reports twenty external users in the pilot. Only three of them have booked a viewing or set a price alert, and nobody has reached day seven, so we don't claim retention. These numbers come from our own records and have not been audited by anyone outside the team. The unit economics are a model on published cloud prices. So, that is the problem and where the evidence stands. I'll hand over to Speaker 2 to show how we built it.

*Advance: Click as you say "I'll hand over to Speaker 2". Next: HANDOFF to Speaker 2. Speaker 2 is already standing.*


## Speaker 2: Architecture and AI-native development

### Slide 4. Application architecture in local Kubernetes  (2:10 to 2:55, 45 s)

Thank you. The architecture is simple on purpose. The front end is React in Russian, Kazakh and English. It talks to a FastAPI backend through one OpenAPI contract: we generate the TypeScript client from it, and CI fails if the two drift apart. Data is in PostgreSQL behind PgBouncer, and a unique index guarantees one confirmed booking per viewing slot. External services, such as OpenStreetMap and Telegram, are called through one client with timeouts, retries and a circuit breaker. So when a map service is down, one block on the page is unavailable and the listing still works.

*Advance: Click after "the listing still works." Next: Next: how we built this.*

### Slide 5. How every change was built  (2:55 to 3:40, 45 s)

We built it AI-natively, with Claude Code and Codex, using four practices. Specification engineering: the PRD, data model and API contract come before the code. Context engineering: AGENTS.md and our decision records tell the agent the boundaries and commands. Loop engineering: a bug fix starts with a failing test, and the agent iterates until it passes. We also wrote three custom skills, for example one that audits API drift. Every change goes through a GitHub Issue, a branch and a pull request, and CI runs lint, types, tests, browser tests and security scans. On main today, four hundred thirty-eight tests pass.

*Advance: Click after "four hundred thirty-eight tests pass." Next: "The fourth practice is graph engineering."*

### Slide 6. A Telegram request reached Codex and GitHub  (3:40 to 4:20, 40 s)

The fourth practice is graph engineering. Our orchestrator is a state graph: intake, planning, development in a sandbox, QA, and a human gate before production. Our code decides which step comes next, so the model cannot skip QA or the human gate. We ran it for real once from a Telegram text message: Codex wrote the change and passed QA after a retry, and an operator finished opening the pull request by hand. Voice commands and promotion to production are not verified. That's how we built and verified the application. Speaker 3 will now show you the product and how it behaves under load.

*Advance: Click as you say "Speaker 3 will now show you". Next: HANDOFF to Speaker 3. Speaker 3 takes the laptop.*


## Speaker 3: Demo, infrastructure and results

### Slide 7. Demo: compare flats by what they cost  (4:20 to 5:20, 60 s)

Thanks. This is our public site, turaq.com.kz. I'll show one thing: what a flat really costs. I choose Almaty, set my budget to three hundred twenty thousand tenge a month, sort from highest, and search. I open the first flat, a one-room apartment. The rent is two hundred sixty thousand. Add nineteen thousand for utilities, and the real monthly total is two hundred seventy-nine. But look at move-in day: a deposit of two hundred sixty, and an agent's commission of another two hundred sixty. To get the keys you need seven hundred ninety-nine thousand tenge, three times the advertised rent. You know that before you make a single call. These listings are demonstration data, and the photos are stock.

**Actions during the demo**

- Before the defense: open https://turaq.com.kz in a second tab, click English, zoom the browser to 125%.
- 0:00  City: Almaty. Max monthly total: 320000. Sort by: Monthly total, highest first. Press Search.
- 0:15  Open the first flat (1 room, 37 m2, Nauryzbay). Direct link if needed: turaq.com.kz/listings/14
- 0:25  Point at Rent 260 000, then Utilities 19 000, then Monthly total 279 000.
- 0:35  Point at Deposit 260 000, then Commission 260 000.
- 0:45  Point at Move-in cost 799 000. Say the three-times line. Say the listings are demonstration data.
- 0:55  Switch back to the deck, slide 8.
- If anything takes more than 10 seconds: stop, and narrate the screenshot on slide 7.
- Do not sort lowest first: the public site currently has test listings with nonsense titles at the low end.

*Advance: Switch to the browser at once. Come back to the deck at 0:55 and click to slide 8. Next: "What you just saw runs on..."*

### Slide 8. Drilled on one laptop, public at turaq.com.kz  (5:20 to 5:55, 35 s)

What you just saw runs on a VPS with Docker Compose, over HTTPS. We tested the production-shaped setup separately, on Kubernetes on one laptop, with OpenTelemetry for traces, metrics and logs. We killed an API pod and all seventy requests were still answered. A broken release rolled itself back. A backup restored in twenty seconds. We have not run this Kubernetes setup in a cloud.

*Advance: Click after "in a cloud." Next: "Finally, load."*

### Slide 9. Load test: passes to 10K, fails from 25K  (5:55 to 6:40, 45 s)

Finally, load. We ran all seven tiers, from one thousand to one hundred thousand users. Three pass: up to ten thousand, p95 stays under a hundred milliseconds. Four fail our two-second limit, starting at twenty-five thousand, where the API runs out of CPU. Earlier rounds found real bottlenecks: password hashing exhausted memory at 5K, and fixing it took errors from eighty percent to zero. Our next steps are more CPU, a cloud load test and measuring retention. Turaq does one thing: it tells you what a home will cost before you call. Thank you, we're happy to take your questions.

*Advance: Do not click. Stay on this slide for Q&A. Next: Close: "Thank you, we're happy to take your questions."*
