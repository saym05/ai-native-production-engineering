# Growth loop and funnel (issue #46)

**There is no real traffic yet.** Turaq has not been launched to users. No conversion, retention or
virality figure exists, and nothing here may be quoted as one. Whether people share listings at all
is an untested hypothesis.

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

## Private analytics dashboard (issue #46)

Set TURAQ_ANALYTICS_USER_ID on the API to the numeric ID of an existing, verified
operator account. Leave it unset to deny everyone. Restart the API after changing
the setting. Recheck the account ID after any database restore or replacement.
Sign in normally and open /admin/analytics. Remove the setting and restart to revoke.
There is no change to landlord, renter or deposit permissions.

The period ends today UTC. Created accounts count surviving user records created
during the period, including test accounts. Event counts are per tab session.
The signup/visit ratio is approximate. Anonymous counters cannot establish a
person's identity or course membership. Verify external participants separately.
The return metric includes only first visits at least 14 days old and counts
returns on days 7 through 13 in the same browser.

### Pilot verification and export

Apply Alembic through 0010 before enabling the updated API. Back up the database
before rollout. This forward migration adds an empty pilot_members table. No
existing registrations or anonymous counters are converted to verified members.
Check the API and GUI with an operator and a non-operator after deployment.

The participant supplies their own numeric ID from the signed-in header.
Confirm consent for account-level D7 measurement, course exclusion and one
account per person independently. Enter only verified external accounts in the
dashboard. Repeat the ID to remove the record and D7 flag upon withdrawal.
The roster is cumulative and private. Account IDs are never included in CSV.
A record of a booking or an existing price alert counts as pilot activation.
The operator, test users and course members must not be enrolled. Anonymous
session metrics cover all traffic and cannot be filtered retrospectively.

An authenticated app open on registration date + 7 UTC sets one boolean for
participants verified before that day. DNT/GPC suppress the client request.
Only completed D7 days count. Missed authentication, opt-out or network failure
can undercount returns. The separate anonymous browser metric uses days 7–13.
CSV rows distinguish cumulative pilot counts, period registrations and daily
tab counters. The aggregate ratios are not individual paths through the funnel.
