# Growth loop and funnel (issue #46)

## Launch evidence

17 December 2026 · [Issue #148](https://github.com/saym05/ai-native-production-engineering/issues/148)

| Observation | Source | Interpretation |
|---|---|---|
| 70 listings across seven cities | [Public catalogue](https://turaq.com.kz/) and [listings API](https://turaq.com.kz/api/v1/listings?page_size=50), checked on 17 December | Includes demonstration inventory. Listing counts cannot establish demand. |
| 15 interviews under the expanded criteria | [Team screening review](cusdev-log.md#seven-city-review) | The original two-city subset contains 11 of these people. |
| Invitations sent | Team report on 17 December | Recipient count, responses and verified external registrations remain unconfirmed. |

The [analytics dashboard](https://github.com/saym05/ai-native-production-engineering/pull/174) was shown in a team screenshot. The post-outreach count requires a fresh export. Report the verified external total against the target of 20 only after checking consent, course membership and duplicates. Keep IDs and contact details private.

For each release based on feedback, record the UTC feedback time, anonymized problem, labelled issue, specification change, PR, deployment time and public changelog link. Measure elapsed time from feedback to release. Count only completed cycles.

## The loop

1. A renter opens a listing and sees the full monthly cost.
2. They press "Share the monthly cost" (the device share sheet, or copy to clipboard) or "Send on
   Telegram". The message carries the monthly total, "+ utilities" when unknown, and the move-in
   cost, so the number that other listing sites leave out travels with the link.
3. The person who receives it lands on that listing without signing up.
4. They can search, book a viewing or set a price alert, and share in turn.

Links are tagged so the visit can be told apart:

| Where | `utm_source` | `utm_medium` | `utm_campaign` |
|---|---|---|---|
| Copy to clipboard | share | copy | listing_cost |
| Device share sheet | share | native | listing_cost |
| Telegram button | telegram | telegram | listing_cost |

The shared text is a snapshot: if the lister changes the price, the page shows the new one.

## Funnel

`visit` -> `search` -> `detail` -> `booking` or `alert`, plus `first_visit`, `signup`, `share` and
`return_d7`.

| Event | Sent when |
|---|---|
| visit | the app is opened |
| first_visit | the app is opened by a browser that has not opened it before |
| search | the search form is submitted |
| detail | a listing page loads |
| share | a share or Telegram button is used |
| signup | an account is created |
| booking | a viewing is booked |
| alert | a price-drop alert is created |
| return_d7 | the same browser opens the app 7 to 13 days after its first visit |

Each event is sent at most once per tab session, so a count means "tab sessions that reached the
step", not people and not clicks. A visitor who arrives on a shared link can reach `detail` and
`booking` without `search`, so read the steps per source.

## Privacy

- First-party only: `POST /api/v1/events` on our own origin. No third-party script, pixel or cookie.
- The server stores counters keyed by day, event and the three UTM values (`funnel_counts`). It
  stores no visitor, session, user or listing id, no IP address and no user agent. The session
  token is not sent with events. (Web server access logs are a separate thing and are not part of
  this table.)
- UTM values and event names are closed lists, so free text cannot be written.
- In the browser: `sessionStorage` holds the UTM tags and which steps were sent; `localStorage`
  holds the first-visit date and whether the day-7 return was sent. Neither is an identifier.
- Do Not Track and Global Privacy Control switch all of it off: nothing is sent or stored.
- Whether this needs a notice or consent under Kazakh law has not been checked by a lawyer.

## Limits, honestly

- The endpoint is anonymous, so anyone can inflate the counts. A shared limit of 600 events per
  minute per API process bounds the damage (`TURAQ_FUNNEL_EVENTS_PER_MINUTE`); storage stays small
  because rows are counters. Under a flood, real events are dropped with 429.
- Clearing storage, private windows and a second device all look like new visitors.
- Days are UTC.

## Report

```bash
cd backend
uv run python -m scripts.funnel_report --days 30
```

It prints the steps per source and two retention figures:

- day-7 return: `return_d7` / `first_visit`, counting only first-visit days at least 14 days old;
- the PRD's definition: renters with an account older than 7 days who have a price alert.
