# Acceptance criteria

Each criterion is checked by the test named next to it (`backend/tests/`).

| ID | Criterion | Test |
|---|---|---|
| F1.1 | Utilities included: monthly total equals rent | test_costs::test_utilities_included_total_is_rent |
| F1.2 | Utilities excluded and unknown: total equals rent and is flagged incomplete | test_costs::test_unknown_excluded_utilities_marks_incomplete |
| F1.3 | Move-in cost = monthly total + deposit + rent × commission %, rounded half up | test_costs::test_known_utilities_added_and_commission_rounded |
| F2.1 | Budget filter uses the monthly total, not the rent | test_api::test_search_filters_by_total_not_rent |
| F2.2 | Distance search returns only listings inside the radius, with distance | test_api::test_geo_search_radius_and_distance |
| F3.1 | A second renter cannot book a booked slot (409) | test_api::test_booking_flow_and_double_booking |
| F3.2 | Eight concurrent attempts on one slot produce exactly one booking | test_api::test_concurrent_bookings_only_one_wins |
| F3.3 | A cancelled slot can be booked again | test_api::test_booking_flow_and_double_booking |
| F4.1 | A price drop creates one notification per watcher; a rise creates none | test_api::test_price_drop_creates_one_notification_per_watcher |
| F4.2 | Telegram webhook without the secret token is rejected | test_api::test_telegram_webhook_secret_and_linking |
| F5.1 | Nearby degrades to `available: false` when the provider is down | test_api::test_nearby_degrades_when_provider_disabled |
| F6.1 | Only listers create listings; only the owner edits | test_api::test_renter_cannot_create_listing, test_only_owner_can_update |
| F6.2 | Users cannot cancel another user's booking | test_api::test_cannot_cancel_someone_elses_booking |
| F3.4 | A slot of an archived listing cannot be booked (409) | test_api::test_archived_listing_cannot_be_booked |
| F4.3 | Removing the utilities amount is not announced as a price drop | test_api::test_removing_utilities_amount_is_not_a_price_drop |
| F6.3 | An explicit null for a required field in an update is rejected (422) | test_api::test_patch_rejects_null_for_required_fields |
| G1 | The funnel stores counters only and rejects unknown values | tests in backend/tests/test_funnel.py |
