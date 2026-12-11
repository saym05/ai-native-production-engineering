# ADR-0004: No double booking via a partial unique index

Status: accepted, 2026-12-11. Issue #12.

Decision: `bookings` has a unique index on `slot_id` where `status = 'confirmed'`. The API inserts and maps the integrity error to HTTP 409.

Why: a check-then-insert in application code races under load; row locks need extra round trips. The database enforces the invariant for every writer, including agents and scripts. Verified by `test_concurrent_bookings_only_one_wins` (8 parallel requests, exactly one 201).

Consequence: cancelling frees the slot without deleting history.
