# Data model

Version 0.1, 2026-12-11. Source of truth: `backend/app/models.py` and Alembic migrations in `backend/migrations/versions/`.

| Table | Key columns | Invariants |
|---|---|---|
| users | id, email (unique), password_hash, role (renter, lister), telegram_chat_id | email stored lowercase |
| listings | owner_id, city, district, address, lat, lng, rooms, rent_kzt, utilities_included, utilities_kzt, deposit_kzt, commission_pct, monthly_total_kzt, monthly_total_complete, status | rent > 0; 0 <= commission <= 100; monthly_total recomputed on every write |
| price_changes | listing_id, old_total_kzt, new_total_kzt | written only when the monthly total falls; not when it shrinks only because the utilities amount was removed |
| viewing_slots | listing_id, starts_at, ends_at | unique (listing_id, starts_at); ends_at > starts_at |
| bookings | slot_id, renter_id, status (confirmed, cancelled) | at most one confirmed booking per slot (partial unique index) |
| price_alerts | user_id, listing_id | unique per user and listing |
| notifications | user_id, kind, payload, idempotency_key, sent_at, attempts | idempotency_key unique; at most 5 delivery attempts |
| funnel_counts | day, event, source, medium, campaign, count | primary key on the first five; aggregate counters only, no visitor, user or listing id |

Indexes: `ix_listings_search (city, status, monthly_total_kzt)` for the main search; `ix_listings_geo (lat, lng)` for the bounding-box prefilter.

Migrations are forward-only and run as a pre-deploy job (`alembic upgrade head`).
