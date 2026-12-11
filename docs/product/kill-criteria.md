# Kill and Pivot Criteria

- Committed: 2026-12-11, issue #8
- Set before any interview took place. At the time of writing, `cusdev-log.md` does not exist on main and contains zero interview rows. These thresholds must not be edited after interviews start; if the team changes them, the change goes through a new labelled Issue that states why, and the old values stay in git history.

## Scope

The criteria apply to the first 15 qualifying interviews (requirement 1.3): at least 10 renters (people who searched for a long-term rental in Almaty or Astana in the last 6 months) and at least 5 listers (landlords or agents who rented out a flat in the same period). People who fail the screener in `cusdev-script.md` do not count.

All counts are based on past behavior described in the interview ("the last time you..."), not on opinions about a future product.

## Hypotheses and thresholds

| ID | Hypothesis | Signal counted | Continue if | Kill or pivot if |
|---|---|---|---|---|
| H1 | Renters are surprised by the total cost | Renter describes a specific past case where utilities, deposit or commission were higher than expected, or learned only after contacting the lister | 5 or more of 10 renters | 2 or fewer of 10 renters |
| H2 | Commission and deposit are a real money problem | Renter names an amount paid in commission or deposit in their last search that strained their budget, or a deal they dropped because of it | 4 or more of 10 renters | 1 or fewer of 10 renters |
| H3 | Viewing coordination wastes time | Renter reports at least 3 contacted listings or at least one wasted trip (flat already rented, lister did not show) in their last search | 5 or more of 10 renters | 2 or fewer of 10 renters |
| H4 | Listers will enter structured cost data | Lister describes how they currently answer cost questions and agrees to list one real flat with all cost fields in the pilot | 3 or more of 5 listers | 0 or 1 of 5 listers |
| H5 | People commit, not just compliment | Any commitment from the list in `cusdev-script.md` (follow-up call, introduction, pilot participation, LOI) | 5 or more of 15 interviewees | 1 or fewer of 15 |

Results between the two thresholds mean "inconclusive": run 5 more interviews for that hypothesis before deciding.

## Decisions

| Outcome | Decision |
|---|---|
| H1 and H2 hit kill thresholds | Kill the cost-transparency wedge. Pivot candidate: viewing coordination only (H3), if H3 continues |
| H3 hits kill threshold | Drop viewing-slot booking as a headline; keep it only if required by Track B scope, and say so in the defense |
| H4 hits kill threshold | Pivot supply side: team enters cost data manually from lister calls (concierge), or move to agency partners only |
| H5 hits kill threshold | Treat all interest as zero signal; do not start V1 build of the related feature |
| All of H1 to H4 hit kill thresholds | Pivot the product. Document the pivot in a new ADR before writing code |

## Other kill signals (from validation experiments in issue #9)

- Fake-door page: thresholds for the high-intent event are set in `validation/fake-door.md` before launch.
- Concierge pilot: if fewer than 3 of 5 pilot users act on a cost summary we send (contact the lister or book a viewing), the cost summary does not create value on its own.

## What this file is not

It is not a result. No hypothesis above has been tested as of 2026-12-11.
