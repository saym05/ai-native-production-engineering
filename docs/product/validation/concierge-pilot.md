# Concierge Pilot Protocol (Telegram)

- Issue: #9 (protocol). Running the pilot needs its own labelled Issue.
- Requirement: 1.4, method 3 (deliver the outcome manually to 5 real users before automating)
- Status on 2026-12-11: **Protocol only. 0 participants.**

## What we deliver manually

For a renter: they send us links to rental listings in Almaty (any site). A team member contacts each lister, asks for utilities, deposit and commission, and replies in Telegram with a cost summary and, if the renter wants, a viewing time agreed with the lister.

This tests the core value (total monthly cost and viewing coordination) without any code.

## Participants

- 5 renters who pass the renter screener in `cusdev-script.md` and are actively searching now.
- Recruited from interviews (commitment "Pilot") or from the fake-door reserve_submit event.
- Excluded: team members, their close friends and family.

## Setup

1. One team Telegram account used only for the pilot (not a personal account).
2. One private spreadsheet (not in GitHub) with: participant ID (P-01 to P-05), listing link, date received, lister contacted (yes/no), fields obtained, time spent by the team, reply sent at.
3. Message templates below.

## Message templates

Cost summary (EN):
```
Listing: <link>
Rent: <amount> KZT/month
Utilities: <amount or range> KZT/month (<included / estimate / exact, per lister>)
Deposit: <amount> KZT (one time)
Commission: <amount> KZT (one time)
Monthly total: <rent + utilities> KZT
Move-in cash: <rent + deposit + commission> KZT
Source: lister replied on <date>. Not verified by documents.
```

Cost summary (RU):
```
Объявление: <ссылка>
Аренда: <сумма> тг/мес
Коммунальные: <сумма или диапазон> тг/мес (<включены / примерно / точно, со слов арендодателя>)
Депозит: <сумма> тг (один раз)
Комиссия: <сумма> тг (один раз)
Итого в месяц: <аренда + коммунальные> тг
При заселении: <аренда + депозит + комиссия> тг
Источник: ответ арендодателя от <дата>. Документы не проверялись.
```

When contacting a lister, say honestly who we are: "I am helping a student find a flat; can you tell me the utilities, deposit and commission?" Do not pose as the renter.

## Duration and measures

Run for 7 days per participant.

| Measure | How recorded |
|---|---|
| Listings received per participant | Spreadsheet |
| Share of listings where the lister gave all three cost fields | Spreadsheet |
| Team minutes per listing | Spreadsheet |
| Participant acted on a summary (contacted lister, booked viewing, dropped listing) | Asked at day 7, recorded as past behavior |
| Participant asked to continue after day 7 | Yes or no |
| What broke | Free text, see below |

Kill signal (from `kill-criteria.md`, issue #8): fewer than 3 of 5 participants act on a summary.

## What broke / what users valued (fill after the pilot)

| Participant | What broke | What they valued (their words) | Acted on summary? |
|---|---|---|---|
| P-01 | | | |
| P-02 | | | |
| P-03 | | | |
| P-04 | | | |
| P-05 | | | |

## Privacy

Listing links and lister replies stay in the private spreadsheet. Only anonymized, aggregate results come to GitHub.
