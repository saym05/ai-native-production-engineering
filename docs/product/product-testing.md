# Product testing, activation and iteration (issue #45)

**Status on 2026-12-13: 0 testers, 0 sessions, 0 iteration cycles.** Fill this only with what happens.

## Before anyone can test

The app is not on a public address. Until it is, test in person on a team laptop
(`.\start-turaq.ps1`, then `http://localhost:5173`). Demo listings are invented: say so to the tester.
Remote testing and the Day-7 figure need the public deployment.

## Who counts

Someone outside the course who searched for or let a flat in Almaty in the last 6 months.
Twenty people are needed, or five lister teams.

## Session, 15 minutes

1. Read the consent line from [cusdev-script.md](cusdev-script.md). Record no names.
2. Give one task, then stay silent.
   - Renter: "Find a two-room flat you could afford and tell me what you would pay to move in."
   - Lister: "Put your flat up and say what a tenant would pay per month."
3. Write down where they stop, what they say, and whether they reach the core action.
4. Ask them to fill the feedback form (`feedback-form.gs` creates it in your Drive).

**Core action:** a renter opens a listing and books a viewing; a lister publishes a listing.
**Activated:** reached the core action without help.

## Recruiting links, so the source can be counted

`/?utm_source=<source>&utm_medium=<medium>&utm_campaign=pilot1`, for example
`utm_source=telegram&utm_medium=chat` or `utm_source=flyer&utm_medium=qr`.
The funnel is `visit -> search -> detail -> booking or alert`, plus `signup`, `share`, `return_d7`
(see [GROWTH.md](GROWTH.md)). Read counters from the `funnel_counts` table.

## Activation and retention log

| Date | Tester code | Persona | Source | Reached core action (y/n) | Stopped at | Came back in 7 days (y/n) |
|---|---|---|---|---|---|---|

## Iteration log (3 cycles, each under 24 hours)

A cycle counts when real feedback leads to an Issue, a merged pull request, a line in
`CHANGELOG.md` and a message back to the person, with both times recorded.

| Cycle | Feedback received (time) | Issue | Pull request | Shipped (time) | Told the user (time) | Hours |
|---|---|---|---|---|---|---|

## Five-person concierge pilot and fake door

Steps and thresholds: [validation/concierge-pilot.md](validation/concierge-pilot.md),
[validation/fake-door.md](validation/fake-door.md). Letters of intent:
[validation/loi-template.md](validation/loi-template.md).
