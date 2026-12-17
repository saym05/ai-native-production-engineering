# Telegram delivery check for issue #25

On 2026-12-16 at 12:59:38 UTC a local Windows session called
`scripts/ops/oncall/responder.py` using `send_phone` and `http_transport`.
A one-time private pairing selected the recipient. The sender posted a single
message explicitly marked as a DEV test to the Telegram Bot API.

- The API acknowledged the send in 0.41 seconds, measured around the sender call with a monotonic clock.
- The recipient supplied a screenshot of the matching message at 17:59 local time.
  The screenshot and pairing code are excluded from the repository.
- No incident was induced. This check excludes detection, Alertmanager routing,
  model diagnosis and device notification latency. It cannot establish the two-minute target.

The earlier [cluster drill](alert-drill.txt) used a mock receiver.
Repeat the cluster drill with a real receiver to measure end-to-end delivery.
