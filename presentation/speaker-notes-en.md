# Speaker notes (English)

Planned total: 6:38 of the 7:00 limit, which leaves 22 seconds for transitions and the demo switch.
Square brackets mark facts the team must fill from the repository. Do not say a number on stage unless it is in `audit/evidence-register.md`.

## 1. Product and team (0:10)
"We are [team]. We built [product], which helps [target customer] to [core job]. I'm [name], and with me are [names]."

## 2. Problem and gap (0:38)
"The idea came from [origin]. Our customer is [ICP]. Today they [current workaround], which costs them [time or money, from interviews]. We picked Track [A or B] with [reference product] as the benchmark. Compared with [3 competitors], the gap is [gap]. A chatbot prompt cannot close it because [anti-wrapper reason: state, integration, or real-time action]."

## 3. Validation (0:58)
"Before writing code we ran the four gstack reviews. They made us cut [item] and change [item].
We did [N] Mom Test interviews with [persona]. The top pains were [1], [2] and [3]. The interviews killed one assumption: [assumption], so we changed [spec change].
For demand we used [methods]. Result: [numbers].
We now have [N] external users; [N] of them reached the core action. We shipped [N] fixes within 24 hours of feedback, all listed in CHANGELOG.md."
If any number is below the requirement on the slide, say it plainly and give the reason in one sentence.

## 4. Application architecture (0:38)
"Here is one request end to end. The browser calls [frontend], which talks to the API only through the OpenAPI 3.1 contract; CI fails if the two drift. The API stores data in [database], pushes slow work to [queue], and calls [external APIs] with timeouts, retries and a circuit breaker."

## 5. AI-native pipeline (0:52)
"Every change starts as a labeled GitHub Issue. Specs live in docs/specs, and AGENTS.md gives the agents our commands and boundaries. Each coding task runs in a loop with a hard budget of [N] retries and [N] tokens.
The orchestrator is a graph. Intake can refuse a request. If QA fails and budget is left, work goes back to the dev agent; when the budget runs out, a human gets it. Nothing reaches production without a human approval.
One real run: Issue #[n], [duration], [retries], [tokens], [cost]."

## 6. Skills, QA and mobile (0:38)
"We use [N] open-source skills and [N] custom ones, for example [custom skill] which checks [what]. Every PR passes [gates].
Here is the phone flow: I sent [message] from Telegram. The bot opened Issue #[n], wrote the spec, implemented it, ran [N] tests, deployed to dev, and replied with the preview link in [time] for [cost]."

## 7. Demo (0:58)
Follow `demo-script.md`. One feature, four steps at most. If the live app fails, switch to the backup recording and keep talking.

## 8. Infrastructure (0:42)
"A user hits [domain].kz over TLS (SSL Labs [grade]). The ingress routes to the [platform] cluster, where the API scales with an HPA from [min] to [max] pods. Postgres sits behind [pooler]. Every service sends traces, metrics and logs to the OpenTelemetry collector. When p95 or the error rate breaks the SLO, the phone gets an alert with a read-only diagnosis from the AI on-call agent."

## 9. Load tests (1:04)
"We tested seven tiers, from 1,000 to 100,000 target users. Target users are not simultaneous sessions: by Little's Law, concurrent users equal arrival rate times session time, so 100,000 users became [N] concurrent virtual users, [N] of them real browsers.
The first thing to break was [bottleneck] at [tier]. We fixed it with [fix], and p95 went from [before] to [after].
At 100,000 users we measured [RPS], p95 [ms] and [error rate]."
Close with the single strongest verified result.
