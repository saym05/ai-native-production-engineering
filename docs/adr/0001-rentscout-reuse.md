# ADR-0001: Do not import RentScout code; build a new application in this repository

Status: accepted, 2026-12-11. Issue: #7.

## Context

`saym05/rentscout` (commit `73b7244`, 2026-10-20) is a working rental-comparison app built for an earlier course assignment ("Part II", per its `docs/brainstorming.md`). The final project must go from validated demand to a production system (`final-project-requirements.md`). The grading agent audits commit history and timestamps, and requires validation artifacts before application code.

## Comparison

| Criterion | Extend RentScout (import code) | New app in this repo, RentScout as reference only |
|---|---|---|
| Development time | Saves the UI and the cost-normalisation logic (roughly 1 of 6 days). Stack still has to change: SQLite to PostgreSQL, add auth, OpenAPI 3.0.3 to 3.1, add CI, containers, external APIs | About 1 extra day to rebuild a smaller, focused UI and domain layer |
| Academic requirements | Earlier graded work would appear as final-project commits. Needs instructor approval. Code would predate the validation artifacts | Clean history: validation, specs, then code, all through labelled Issues |
| Existing functionality | Search, compare, favourites, duplicate hints, 126 backend tests (self-reported) | Starts empty; reuses ideas (honest monthly cost, labelled conversions, no fake data) |
| Product validation | Built for EUR/GBP/CAD demo markets with no interviews | Product can be shaped by KZ interviews from the start |
| Technical complexity | Rework of the storage layer and data model touches most files | Designed for PostgreSQL, auth and concurrency from day one |
| Infrastructure | No Docker, CI, K8s or telemetry to reuse | Same work either way |
| Deadline (17 Dec) | Feasible, but blocked on an academic permission | Feasible without waiting on anyone |

## Decision

Build a new application in this repository. Use RentScout only as a design reference (ideas, not code). No RentScout file is copied. If the instructor later approves reuse, a module may be ported through its own labelled Issue with the source commit named in the commit message.

## Product direction (hypothesis, to be tested in #8 and by interviews)

Track B, row 12 (Airbnb, two-sided marketplace), narrowed to long-term rentals for students and newcomers in Almaty and Astana. Core complexity taken on: geospatial search, viewing-slot calendar locking with no double bookings, and price-drop alerts. The RentScout idea that carries over is showing the full monthly cost (rent, utilities, deposit, commission) in KZT. Every market claim stays a hypothesis until interviews confirm it.

## Consequences

- Product docs (#8, #9) and specs (#11) merge before application code.
- RentScout stays untouched.
