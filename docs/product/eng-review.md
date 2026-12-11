# Engineering Review: Turaq (working name)

- Skill applied: gstack `gstack-plan-eng-review`, frontmatter `version: 1.0.0`, gstack suite `VERSION` 1.61.0.0
- Skill file: `~/.claude/skills/gstack-plan-eng-review/SKILL.md` (Step 0 "Scope Challenge", cognitive patterns) and `~/.claude/skills/gstack-plan-eng-review/sections/review-sections.md` (1. Architecture, 3. Test, 4. Performance, Required outputs: failure modes, NOT in scope). Note: the SKILL.md tells the reader to open `~/.claude/skills/gstack/plan-eng-review/sections/review-sections.md`; the copy actually read is the one next to the installed skill, listed above.
- Date: 2026-12-11
- Issue: #8
- Review target: V1 scope in `ceo-review.md`

## How the review was run

The skill begins with a hard scope gate and asks the user about each issue through AskUserQuestion. It was applied by the AI agent, non-interactively; each gate was replaced by a written recommendation the team approves or rejects in the PR. No architecture is final here: this review feeds the specs issue (#11).

## Step 0. Scope challenge

| Question | Answer |
|---|---|
| Existing code that solves sub-problems | None in this repo (ADR-0001). Framework built-ins should be used where they exist |
| Minimum set of changes | Listings with cost fields, search, viewing slots with lock, Telegram notifications |
| Complexity check (more than 2 new services is a smell) | One API service plus one background worker. The worker exists only for Telegram sends and price-change events. A separate search service is rejected |
| Search check (built-ins first) | Use PostgreSQL with PostGIS for geospatial search instead of a separate search engine; use database constraints for double-booking prevention instead of a distributed lock. Both are boring, proven choices |

## 1. Architecture

```
Browser (Next.js or similar, responsive)
   |
   v
API service  ------------------->  PostgreSQL + PostGIS
   |   (listings, slots,             - listing(cost fields, geom)
   |    bookings, price history)     - viewing_slot, booking (unique per slot)
   |                                 - price_event, outbox
   v
Outbox table --> Worker --> Telegram Bot API
                    |
                    +--> retries with backoff, dead-letter after N tries
```

Key data flow: booking a viewing slot.

```
renter clicks Book
  -> API: INSERT booking(slot_id, renter_id) with UNIQUE(slot_id) WHERE status in (requested, confirmed)
       -> conflict? return 409 "slot taken" + next free slots
       -> ok: same transaction INSERT outbox(notify lister, notify renter)
  -> worker reads outbox -> Telegram send -> mark sent / retry / dead-letter
```

Why the outbox: a Telegram failure must not roll back a booking, and a booking must not be lost if the process dies after commit.

## Shadow paths for main flows

| Flow | Nil or empty input | Upstream error | Conflict or duplicate |
|---|---|---|---|
| Create listing | Missing cost field: 422 with field name | DB down: 503, draft kept client-side | Same lister, same address twice: warn, allow (could be two flats) |
| Search | No area: default to city bounds | PostGIS query timeout: 504, keep filters | n/a |
| Book slot | Slot id unknown: 404 | DB down: 503, nothing booked | Two concurrent bookings: exactly one wins (unique index), the other gets 409 |
| Price change alert | Price unchanged: no event | Telegram 429 or 5xx: retry with backoff | Repeated edits: one alert per listing per day, only when total drops below last notified |

## Failure modes registry

| Failure | Impact | Detection | Mitigation |
|---|---|---|---|
| Double booking via race | Trust loss with listers | Integration test with parallel requests; DB constraint violation metric | Unique partial index, not application-level check |
| Lister cancels slot after booking | Renter travels for nothing | Booking state machine event | Cancellation sends Telegram to renter immediately; state "cancelled_by_lister" counted per lister |
| Telegram bot blocked by user | Missed notifications | Telegram 403 response | Mark channel inactive, show status in UI |
| Stale listing (already rented) | Wasted viewing | Listing age; no-show reports | Auto-hide after 14 days without lister confirmation (value to tune with real data) |
| Fake or bait listings | Trust loss | Reports from renters | V1: manual moderation by the team; automated checks deferred |
| Personal data leak (phone numbers) | Legal and trust risk | Security review | Lister contact shown only after a confirmed booking; no phone numbers in public pages |

## 3. Test plan (required by the skill before code)

- Unit: total cost computation (included, estimate, zero commission, deposit equal to one month).
- Integration: booking concurrency test (N parallel bookings for one slot, exactly one succeeds).
- Integration: outbox worker retries on Telegram 429 and 5xx using a stub server.
- E2E: renter search, open listing, book slot; lister sees booking.

## 4. Performance

Read-heavy search; with a GiST index on listing geometry and a B-tree on total monthly cost, a single PostgreSQL instance should serve the V1 load. This is an engineering assumption to verify in the load tests (requirement 2.6), not a measured result.

## NOT in scope

- Distributed locks, message brokers (Kafka, RabbitMQ): the outbox table is enough for V1
- Separate search engine (Elasticsearch, OpenSearch)
- Payments and escrow (see `ceo-review.md`)
- Scraping third-party listing sites
- Multi-region deployment

## What we cut or changed

1. Changed: double-booking prevention is a database unique constraint, not an application lock or a Redis lock.
2. Changed: Telegram sends go through an outbox and worker, so notification failures never break bookings.
3. Cut: separate search service; PostGIS in the main database.
4. Cut: message broker; outbox table instead.
5. Changed: lister phone number is hidden until a booking is confirmed (privacy and anti-scraping).
6. Added: price-change alerts are rate-limited to one per listing per day to avoid spam from repeated edits.
