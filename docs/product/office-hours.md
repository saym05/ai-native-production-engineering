# Office Hours: Turaq (working name)

- Skill applied: gstack `gstack-office-hours`, frontmatter `version: 2.0.0`, gstack suite `VERSION` 1.61.0.0
- Skill file: `~/.claude/skills/gstack-office-hours/SKILL.md` (Phase 2A "Startup Mode", the Six Forcing Questions, Phase 3 "Premise Challenge", Phase 4 "Alternatives Generation")
- Date: 2026-12-11
- Issue: #8
- Input: product hypothesis in `docs/adr/0001-rentscout-reuse.md` (merged to main in PR #27) and `docs/product/competitors.md`

## How the review was run

The skill is interactive: it asks one question at a time through AskUserQuestion and stops until the founder answers. It was applied here by the AI agent, non-interactively. Every stop gate was replaced by a written assumption, stated below. No founder, team member, renter or landlord answered any question in this document. Where an answer would need customer evidence, the answer is "none yet".

Mode chosen: Startup mode (the project must reach real external users, per requirements 1.5). Stage: pre-product. The skill's routing table says pre-product teams answer Q1, Q2 and Q3; Q4 is added because the 6-day build forces a wedge decision now. Q5 and Q6 are recorded as open.

## Problem statement under review

Hypothesis, not validated: students and newcomers who look for a long-term rental flat in Almaty or Astana cannot see the full monthly cost (rent, utilities, deposit, agent commission) in KZT before they spend time on viewings, and they lose time coordinating viewings with landlords and agents.

## Q1: Demand reality

Question raised: what is the strongest evidence that someone wants this, shown by behavior, not interest?

At the 11 December review, the team had no interviews, users, waitlist or payments. See the [17 December checkpoint](../PROJECT-CHECKPOINT.md) for subsequent fieldwork. The only external facts we hold are about competitors (see `competitors.md`): OLX long-term rental search cards show only title, price, location and date, and the OLX filter list has no commission, utilities or deposit filter (observed 2026-12-11). That shows the information is missing from one incumbent's search view. It does not show that anyone suffers from its absence.

Reviewer position: this is a solution in search of a problem until interviews show renters who paid an unexpected commission or deposit, or who cancelled a deal after learning the real cost. Evidence that would change this position: at least the thresholds in `kill-criteria.md`.

## Q2: Status quo

Question raised: what do renters do today, even badly, and what does it cost them?

Answer now (hypothesis, not validated): they browse krisha.kz and OLX, message or call each lister to ask about utilities, deposit and commission, and arrange viewings by phone or messenger. Some may use agents. We do not know how many listings they contact, how long a search takes, or what they pay in commission. These are the first numbers the interviews must collect (see `cusdev-script.md`, issue #9).

Reviewer position: if renters say the phone call to ask "what is the total" takes 2 minutes and is not painful, the cost wedge is weak. The status quo, not krisha.kz, is the real competitor.

## Q3: Desperate specificity

Question raised: name the actual human who needs this most, and the consequence they face.

Answer now: we cannot name one. Two candidate personas, both hypotheses:

1. A first-year university student from another region moving to Almaty or Astana, with a fixed monthly budget from family or a stipend. Consequence if unsolved (hypothesis): money for the deposit and commission is not in the budget, the deal falls through, or they move into a worse flat late.
2. A newcomer relocating for work (domestic or foreign), without local contacts. Consequence (hypothesis): overpays because they cannot judge the market.

Reviewer position: "students and newcomers" is a filter, not a person. Before writing the PRD, the team must interview people who searched for a flat in the last 6 months and pick one persona.

## Q4: Narrowest wedge

Question raised: what is the smallest version someone would use or pay for this week?

Answer now (hypothesis): a single city search page where every listing shows one number, the total first-month cash needed and the recurring monthly cost in KZT, with a breakdown, plus one button to request a viewing slot. No account needed to search.

Reviewer push ("what if the user did nothing at all?"): a concierge version, where the team posts a short Telegram summary of the total monthly cost for listings a renter sends us, needs no product at all. This is planned as the concierge pilot in issue #9.

## Q5: Observation and surprise

Open. Nobody has watched a renter search for a flat. Assignment below.

## Q6: Future-fit

Open. Reviewer note: "AI will improve" is not a thesis. A possible thesis to test: listing platforms keep monetizing listers through promotion (krisha.kz sells paid packages and "Hot"/"TOP" services; see `competitors.md`), so renter-side transparency stays underserved. This is a hypothesis.

## Premise challenge (Phase 3)

| # | Premise | Status |
|---|---|---|
| P1 | Renters do not know the full monthly cost until they contact the lister | Hypothesis, not validated. Partly supported for OLX search cards only |
| P2 | Unexpected commission or deposit is a real money pain for students and newcomers | Hypothesis, not validated |
| P3 | Price-drop alerts are a reason to switch | Weak. OLX's App Store description already says it notifies users about price drops on favorites (accessed 2026-12-11). Not a differentiator |
| P4 | Landlords or agents will enter utilities, deposit and commission as structured fields | Hypothesis, not validated. This is the largest supply-side risk |
| P5 | Viewing coordination is painful enough that listers want a slot calendar | Hypothesis, not validated |

## Alternatives (Phase 4)

| Approach | Summary | Effort | Risk |
|---|---|---|---|
| A. Minimal viable | One city, cost-transparent listing search with a cost breakdown, viewing-slot booking, no payments | M | Medium: depends on supply side entering data |
| B. Ideal architecture | Two-sided marketplace in two cities with verified listers, viewing calendar, reviews, alerts, deposits held in escrow | XL | High: does not fit a 6-day build; escrow needs a licensed payment partner |
| C. Lateral | No marketplace: a Telegram bot that takes a krisha.kz or OLX link and asks the lister for missing cost fields | S | High: depends on third-party sites; scraping them is out of scope (krisha.kz returned HTTP 468 to automated fetch on 2026-12-11) |

Recommendation: A, with C's spirit (Telegram) kept for the concierge pilot only. The gate "user approves the approach" was replaced by this written recommendation; the team must confirm it in the PR review.

## What we cut or changed

1. Changed the lead value from "price-drop alerts" to "full monthly cost in KZT". Reason: OLX already advertises price-drop notifications. Alerts stay as a secondary feature.
2. Cut: one city first (Almaty) for V1. Astana is deferred until Almaty has listings and users. Reason: supply in two cities doubles the cold-start problem.
3. Cut: payments, deposits and escrow. Reason: needs a payment partner and legal review; not testable in 6 days.
4. Changed: the persona is narrowed to "people who searched for a long-term flat in the last 6 months". Final persona choice waits for interviews.
5. Added: kill and pivot criteria written before any interview (`kill-criteria.md`).

## Assignment (one action)

Interview 5 people who rented a flat in Almaty or Astana in the last 6 months, using the past-behavior script from issue #9, and record what the last search cost them in time and money. Do not mention the product.
