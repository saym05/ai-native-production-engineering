# Acceptance criteria

Each criterion is checked by the test named next to it (`backend/tests/`).

| ID | Criterion | Test |
|---|---|---|
| F1.1 | Utilities included: monthly total equals rent | test_costs::test_utilities_included_total_is_rent |
| F1.2 | Utilities excluded and unknown: total equals rent and is flagged incomplete | test_costs::test_unknown_excluded_utilities_marks_incomplete |
| F1.3 | Move-in cost = monthly total + deposit + rent × commission %, rounded half up | test_costs::test_known_utilities_added_and_commission_rounded |
| F2.1 | Budget filter uses the monthly total, not the rent | test_api::test_search_filters_by_total_not_rent |
| F2.2 | Distance search returns only listings inside the radius, with distance | test_api::test_geo_search_radius_and_distance |
| F2.3 | `GET /api/v1/listings` rejects `min_total > max_total` (422) | test_api::test_search_rejects_inverted_total_range |
| F2.4 | `GET /api/v1/listings` accepts `min_total = max_total` (200) and returns only listings with that exact monthly total | test_api::test_search_equal_total_bounds_match_exact_total |
| F3.1 | A second renter cannot book a booked slot (409) | test_api::test_booking_flow_and_double_booking |
| F3.2 | Eight concurrent attempts on one slot produce exactly one booking | test_api::test_concurrent_bookings_only_one_wins |
| F3.3 | A cancelled slot can be booked again | test_api::test_booking_flow_and_double_booking |
| F4.1 | A price drop creates one notification per watcher; a rise creates none | test_api::test_price_drop_creates_one_notification_per_watcher |
| F4.2 | Telegram webhook without the secret token is rejected | test_api::test_telegram_webhook_secret_and_linking |
| F5.1 | Nearby degrades to `available: false` when the provider is down | test_api::test_nearby_degrades_when_provider_disabled |
| F6.1 | Only listers create listings; only the owner edits | test_api::test_renter_cannot_create_listing, test_only_owner_can_update |
| F6.2 | Users cannot cancel another user's booking | test_api::test_cannot_cancel_someone_elses_booking |
| F3.4 | A slot of an archived listing cannot be booked (409) | test_api::test_archived_listing_cannot_be_booked |
| F5.1 | The rent advice rises with viewing requests above the comparables and ignores requests older than 14 days | test_pricing::test_api_suggestion_follows_viewing_requests |
| F5.2 | Google sign-in never takes over an existing password account | test_google_oauth::test_an_existing_password_account_is_not_taken_over |
| F5.3 | A forged state or a missing flow cookie is refused before Google is called | test_google_oauth::test_forged_state_and_missing_cookie_are_refused_without_calling_google |
| F6.1 | A mailed link sets a new password, ends older sessions and works only once | test_password_reset::test_reset_changes_the_password_and_ends_old_sessions, ::test_a_link_works_once_and_an_older_one_dies_with_it; e2e/password.spec.ts |
| F6.2 | The request says the same for known and unknown addresses | test_password_reset::test_an_unknown_address_gets_the_same_answer_and_no_mail |
| F6.3 | Tokens expire, are stored only as hashes, and requests are rate limited | test_password_reset::test_an_expired_or_made_up_link_is_refused, ::test_only_the_hash_of_a_token_is_stored, ::test_one_account_gets_at_most_three_links_an_hour |
| F4.3 | Removing the utilities amount is not announced as a price drop | test_api::test_removing_utilities_amount_is_not_a_price_drop |
| F6.3 | An explicit null for a required field in an update is rejected (422) | test_api::test_patch_rejects_null_for_required_fields |
| F6.4 | `POST /api/v1/listings` rejects `area_m2` of -1 (422) | test_api::test_create_listing_rejects_negative_area |
| F6.5 | `POST /api/v1/listings` rejects `area_m2` of 0 (422) | test_api::test_create_listing_rejects_zero_area |
| F6.6 | `POST /api/v1/listings` rejects `area_m2` of 2001 (422) | test_api::test_create_listing_rejects_area_above_maximum |
| F6.7 | `POST /api/v1/listings` accepts `area_m2` of 1 and creates the listing | test_api::test_create_listing_accepts_one_sqm |
| F6.8 | `POST /api/v1/listings` accepts `area_m2` of 2000 and creates the listing | test_api::test_create_listing_accepts_maximum_area |
| G2 | Only the configured analytics operator can read aggregate reports for 7, 30 or 90 days. Deny access by default and disable caching. | backend/tests/test_analytics.py |
| G1 | The funnel stores counters only and rejects unknown values | tests in backend/tests/test_funnel.py |
| F7.1 | Every state, action and side outside the transition table is refused | test_lifecycle::test_every_combination_outside_the_table_is_refused |
| F7.2 | Only the lister completes, only after the start; illegal transitions are 409, the wrong side 403 | test_lifecycle::test_completion_only_after_the_start_and_only_by_the_lister |
| F7.3 | A no-show is final and a started viewing cannot be cancelled | test_lifecycle::test_no_show_is_final |
| F8.1 | A review is hidden until the other side reviews too | test_reviews::test_review_is_hidden_until_the_other_side_reviews |
| F8.2 | After 14 days the review is shown and no new one is accepted | test_reviews::test_after_14_days_the_review_is_shown_and_the_window_closes |
| F8.3 | One review per side, completed viewings only, strangers get 404 | test_reviews::test_one_review_per_side_and_only_for_completed_viewings |
| F9.1 | Sandbox deposit transitions follow the table and are logged | test_escrow::test_dispute_and_resolution_are_logged |
| F9.2 | A repeated idempotency key changes nothing; a reused key for another action is 409 | test_escrow::test_replaying_a_key_changes_nothing |
| F9.3 | Concurrent release and refund: exactly one succeeds | test_escrow::test_concurrent_release_and_refund_only_one_wins |
| F9.4 | The event log refuses UPDATE and DELETE | test_escrow::test_event_log_cannot_be_rewritten |
| F9.5 | Every deposit response says it is a sandbox | test_escrow::test_every_deposit_response_says_sandbox |
| F10.1 | Median, percentile and range are deterministic | test_insight::test_median_percentile_and_rent_range |
| F10.2 | Below 5 comparables the answer is not enough data | test_insight::test_not_enough_data_below_the_threshold |
| F10.3 | Only active listings with the same city and rooms and a known total are compared | test_insight::test_endpoint_compares_only_like_active_listings |
| F11.1 | An unauthenticated GET to `/api/v1/listings/{id}/price-history` for a public listing whose monthly total never changed returns 200 and `[]` | test_price_history.py::test_price_history_empty_for_unchanged_listing |
| F11.2 | After two PATCH requests that change the monthly total, the public history returns exactly that listing's two changes, oldest first by `changed_at`, with the correct `old_total_kzt` and `new_total_kzt` for each | test_price_history.py::test_price_history_returns_two_changes_oldest_first |
| F11.3 | Price history for an unknown listing id returns 404 | test_price_history.py::test_price_history_unknown_listing_returns_404 |
| Q1 | A price change only writes the outbox; the worker sends it | test_worker::test_a_price_change_request_only_writes_the_outbox |
| Q2 | Failures back off (30, 60, 120, 240 s) and stop after 5 attempts | test_worker::test_failures_back_off_and_stop_at_the_attempt_limit |
| Q3 | Two workers send every message exactly once | test_worker::test_two_workers_send_every_message_exactly_once |

G3. Only the operator can confirm or exclude a pilot account. Repeat enrollment
must not inflate progress. D7 counts only completed eligible days. CSV excludes IDs.
See backend/tests/test_analytics.py and frontend/src/pages/AnalyticsPage.test.tsx.
