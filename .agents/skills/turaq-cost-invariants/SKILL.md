---
name: turaq-cost-invariants
description: Reviews a Turaq change for broken money and booking invariants. It checks that the honest monthly total (monthly_total_kzt, monthly_total_complete) is only derived in apply_cost(), that input schemas cannot mass-assign it, that the one-confirmed-booking-per-slot index exists in both the model and a migration, and it runs the cost, price-drop and booking tests. Use before approving any PR that touches backend/app/costs.py, models.py, schemas.py, routers/listings.py, routers/bookings.py, notifications.py or migrations, and when the orchestrator QA node needs a domain review.
---

# Turaq cost and booking invariants reviewer

Turaq's core promise is the honest monthly cost in KZT (PRD feature F1) and no double booking
(F3). Both are easy to break with a one-line change that every generic linter accepts. This
skill catches those changes.

## When to trigger

Run it when a diff touches any of:

- `backend/app/costs.py`, `backend/app/models.py`, `backend/app/schemas.py`
- `backend/app/routers/listings.py`, `backend/app/routers/bookings.py`, `backend/app/notifications.py`
- `backend/migrations/versions/*`
- or when someone asks to "review pricing", "check the monthly total", "booking race",
  "double booking", or "price-drop alerts".

Skip it for docs-only or frontend-only diffs.

## Invariants

| ID | Invariant | Why |
|---|---|---|
| I1 | `monthly_total_kzt` and `monthly_total_complete` are written only inside `apply_cost()` (`routers/listings.py`), which calls the pure `costs.monthly_cost()` | Search filters and sorts on the stored column. A write anywhere else makes search disagree with the card the renter sees |
| I2 | `ListingIn` and `ListingPatch` have no field for either derived column | `update()` applies the PATCH body with `setattr`, so a field there would let a lister set any total (mass assignment) |
| I3 | Partial unique index `uq_booking_one_confirmed_per_slot` (`WHERE status = 'confirmed'`) exists in `models.py` and in a migration | The database enforces F3.1 and F3.2. The application check alone races |
| I4 | The tests for F1, F2.1, F3 and F4.1 pass | Behaviour, not only structure |

Also review by hand (the script cannot see these):

- A PATCH that lowers the total writes exactly one `PriceChange` row and one notification per
  watcher. A rise writes none (F4.1).
- The commission is rounded half up on rent, not on the total (F1.3).
- Money stays in integer KZT. No floats in a stored total.

## Workflow

1. From the repository root, with the test Postgres running (`docker ps` shows `turaq-pg` on
   55432), run:
   `python .agents/skills/turaq-cost-invariants/check_invariants.py`
2. To prove the detector works, run `python .agents/skills/turaq-cost-invariants/check_invariants.py --self-test`.
   It plants four writes and expects exactly the three illegal ones to be flagged.
3. If I1 fails, move the computation into `apply_cost()` or call it. Never patch the column
   directly.
4. If I2 fails, remove the field from the input schema and add a test showing a PATCH that
   sends it gets ignored or rejected with 422.
5. If I3 fails, add an Alembic migration with the partial unique index. Do not rely on a
   `SELECT` before `INSERT`.
6. If I4 fails, reproduce with `cd backend && uv run pytest -q <test> -x` and fix the code,
   not the test, unless the acceptance criterion in `docs/specs/ACCEPTANCE.md` changed in the
   same PR.
7. Paste the script output into the PR under "Domain invariants".

## Checklist

- [ ] Script result `PASS`, output pasted in the PR
- [ ] Self-test `PASS`
- [ ] Manual items above reviewed for the changed code paths
- [ ] Any new money field is an integer KZT column with a CHECK constraint
- [ ] New acceptance criteria are added to `docs/specs/ACCEPTANCE.md` with test names

## Helper

`check_invariants.py`: standard library only. It uses AST rules (not grep), so the legal
tuple assignment in `apply_cost()` and `PriceChange(old_total_kzt=...)` /
`CostBreakdown(monthly_total_kzt=...)` response building are not false positives. Exit code
1 on any failure, so it can gate CI or the orchestrator QA node.
