# Data model

Version 0.2, 2026-12-12. Source of truth: `backend/app/models.py` and Alembic migrations in `backend/migrations/versions/`.

| Table | Key columns | Invariants |
|---|---|---|
| users | id, email (unique), password_hash, role (renter, lister), telegram_chat_id, google_sub (unique, nullable), session_version | email stored lowercase; a password reset raises session_version, which ends older sessions |
| password_resets | id, user_id, token_hash (unique), expires_at, used_at | only the SHA-256 of a token is stored; a token works once, for 30 minutes; at most 3 per user per hour |
| listings | owner_id, city, district, address, lat, lng, rooms, rent_kzt, utilities_included, utilities_kzt, deposit_kzt, commission_pct, monthly_total_kzt, monthly_total_complete, status | rent > 0; 0 <= commission <= 100; monthly_total recomputed on every write |
| price_changes | listing_id, old_total_kzt, new_total_kzt | written only when the monthly total falls; not when it shrinks only because the utilities amount was removed |
| viewing_slots | listing_id, starts_at, ends_at | unique (listing_id, starts_at); ends_at > starts_at |
| bookings | slot_id, renter_id, status (confirmed, completed, no_show, cancelled), completed_at | at most one confirmed booking per slot (partial unique index); status changes only through the table in `app/lifecycle.py` |
| reviews | booking_id, author_side (renter, lister), rating, text | unique (booking_id, author_side); 1 <= rating <= 5; only for completed bookings |
| deposits (SANDBOX) | booking_id, amount_kzt, state | one per booking; amount > 0, copied from the listing; no money is involved |
| deposit_events (SANDBOX) | deposit_id, idempotency_key, action, from_state, to_state, actor_side | append-only (a trigger refuses UPDATE and DELETE); unique (deposit_id, idempotency_key) |
| price_alerts | user_id, listing_id | unique per user and listing |
| notifications | user_id, kind, payload, idempotency_key, sent_at, attempts, next_attempt_at | idempotency_key unique; at most 5 delivery attempts, with exponential backoff |
| funnel_counts | day, event, source, medium, campaign, count | primary key on the first five; aggregate counters only, no visitor, user or listing id |

`city` is one of the keys in `backend/app/locations.py` (checked on create). `district` is the key of a known district or local area of that city, or the lister's own text. Sources for the names are listed in that module.

Indexes: `ix_listings_search (city, status, monthly_total_kzt)` for the main search; `ix_listings_geo (lat, lng)` for the bounding-box prefilter.

Migrations are forward-only and run as a pre-deploy job (`alembic upgrade head`).

## State machines

Viewing (`app/lifecycle.py`):

| From | Action | To | Who | When |
|---|---|---|---|---|
| confirmed | cancel | cancelled | renter or lister | before the slot starts |
| confirmed | complete | completed | lister | after the slot starts |
| confirmed | no_show | no_show | lister | after the slot starts |

`completed`, `no_show` and `cancelled` are final. A review can be written for 14 days after completion. The other side sees it once both reviews are in or the 14 days are over.

Sandbox deposit (`app/escrow.py`), only for a completed viewing:

| From | Action | To | Who |
|---|---|---|---|
| (none) | initiate | initiated | renter |
| initiated | hold | held | renter |
| held | release | released_to_lister | renter |
| held | refund | refunded_to_renter | lister |
| held | dispute | disputed | either |
| disputed | resolve_release | resolved (released) | renter |
| disputed | resolve_refund | resolved (refunded) | lister |

Every transition locks the deposit row and carries an `Idempotency-Key`. There is no administrator, so a dispute ends only when one side concedes; if neither does, it stays `disputed`.

### External pilot (issue #46)
pilot_members holds one user_id (PK, FK to users, cascade delete), verified_day
(UTC) and returned (D7 boolean). Only the configured operator can enroll or
remove accounts. Anonymous counters have no link to the roster.
