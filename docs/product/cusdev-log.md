# Customer Development Log

- Issue: #9 (template). Rows are added only by the interviewer, after a real interview, each through a labelled Issue or PR.
- Requirement: 1.3, at least 15 qualifying interviews.
- Script: `cusdev-script.md`. Thresholds: `kill-criteria.md`.
- Status on 2026-12-16: **7 interviews conducted. 7 rows.** Nothing below is filled in on anyone's behalf.

## Consent rules

1. Before the interview, say who we are (students), why we ask, and that we sell nothing.
2. Ask for consent to take notes. Ask separately for consent to record audio. No consent means no recording; notes only.
3. Tell the person they can stop at any time and ask us to delete their notes. If they ask, delete the row and note "withdrawn" in the change history (commit message), not the content.
4. Do not interview anyone under 18.
5. Raw audio and raw notes with names stay off GitHub, in a private team folder, and are deleted after the course ends (after 17 December plus grading).
6. Commitments (follow-up call, introduction, pilot, LOI) are recorded only if the person agreed explicitly.

## Anonymization rules

1. ID format: `R-01`, `R-02` for renters; `L-01`, `L-02` for listers; `X-01` for excluded (failed screener).
2. Never write a name, phone number, Telegram handle, email, employer, university name, street address or building name in this file.
3. District level is allowed (for example "Bostandyk district"). Exact addresses are not.
4. Quotes: verbatim, short (one or two sentences), in the language spoken, with a translation in brackets if not English. Remove any detail that could identify the person.
5. Money: write amounts exactly as said, in KZT, with "approx." if the person estimated.
6. Interviewer column: team member initials only.

## Column definitions

| Column | Meaning |
|---|---|
| ID | See rule 1 |
| Date | Interview date, YYYY-MM-DD |
| Persona | Renter (student), Renter (newcomer), Renter (other), Lister (owner), Lister (agent) |
| Screener | Pass or Excluded (which question failed) |
| Channel | How we found them (for example "Telegram rental chat", "university dorm board", "referral from R-03"), and interview mode (in person, call, video) |
| Anonymized quotes | 1 to 3 verbatim quotes about past behavior |
| Current workaround | What they actually did last time |
| Money spent | KZT amounts from the last search or letting (commission, deposit, promotion fees) |
| Time spent | Duration of last search or vacancy, contacts, viewings |
| Commitment obtained | None, Follow-up call (date), Introduction (to whom, by ID), Pilot, LOI |
| Kill-criteria signals | Which of H1 to H5 this interview counts toward (see `kill-criteria.md`) |
| Interviewer | Initials |

## Interview log

| ID | Date | Persona | Screener | Channel | Anonymized quotes | Current workaround | Money spent | Time spent | Commitment obtained | Kill-criteria signals | Interviewer |
|---|---|---|---|---|---|---|---|---|---|---|---|
| R-01 | 2026-12-15 | Renter (student) | Pass | WhatsApp | "language barier"; "utilities not included"; "looked smaller than expected" | Used Krisha.kz to search for apartments and translation tools to overcome the language barrier | 350,000 KZT, excluding utilities | Approx. 3 hours; 5 apartments | Agreed to introduce friends who also rent apartments | H1: Positive evidence — utility costs were disclosed only after contacting the landlord | AD |
| R-02 | 2026-12-15 | Renter (student) | Pass | Telegram | "missleading photos"; "apartments already rented even if it was posted for rent"; "roommate disagreements and high price" | Used Krisha.kz, OLX.kz and Telegram groups; contacted landlords before visiting; compared prices and proximity to university | Approx. 45,000 KZT per person per month (40,000 rent + 5,000 utilities) | 3–4 months; 10 listings reviewed; 4 apartments visited | None | H1: Negative; H3: Positive; H5: Negative | AD |
| L-01 | 2026-12-15 | Lister (landlord; studio, Pavlodar) | Pass | WhatsApp | "after learning about the deposit, utility bills, and agency commission, some of them lost interest"; "the total initial cost ... was 257,000 KZT" | Used Krisha.kz, OLX.kz and local WhatsApp groups; explained all additional expenses before scheduling viewings. | Approx. 3,000 KZT on listing promotion | Approx. 14 days; 23 contacts; 6 viewings | Agreed to review a sample listing with a full move-in cost breakdown. | H4: Not established; H5: Positive (follow-up listing review) | ZT |
| L-02 | 2026-12-15 | Lister (landlord; studio, Shymkent) | Pass | Telegram | "most people asked the same questions"; "Utility costs also change every month"; "Some people could not afford the full deposit." | Used Krisha.kz and Telegram groups; arranged viewings by phone; added payment conditions and clarified that no agency commission applied. | 0 KZT (free advertising) | 8 days; 30 contacts; 9 viewings | Agreed to share an anonymized utility bill to help estimate monthly costs. | H4: Not established; H5: Pending (utility bill sharing; qualifying follow-up not confirmed) | ZT |
| L-03 | 2026-12-15 | Lister (landlord; studio, Karaganda) | Pass | Phone call | "Some people canceled their viewings at the last minute"; "the monthly total was approximately 113,000 KZT and the initial cost was 208,000 KZT" | Used Krisha.kz and local Instagram pages; arranged evening viewings via WhatsApp; included estimated monthly expenses and total move-in cost in the listing. | Approx. 4,000 KZT on online promotion | 10 days; 27 contacts; 7 viewings | Agreed to test a listing preview showing total monthly and move-in costs. | H4: Not established; H5: Positive (pilot preview testing) | ZT |
| L-04 | 2026-12-16 | Lister (landlord; studio, Kaskelen) | Pass | WhatsApp | "Some wanted to move in immediately"; "Some students could not afford the initial payment of 219,000 KZT." | Used Krisha.kz, OLX.kz and student Telegram groups; arranged weekend viewings via WhatsApp; stated availability date, monthly costs, deposit and zero commission. | Approx. 2,500 KZT on listing promotion | 6 days; 35 contacts; 10 viewings | Agreed to review a listing with a clear availability date. | H4: Not established; H5: Positive (follow-up listing review) | ZT |
| L-05 | 2026-12-16 | Lister (landlord; 1-room apartment, Almaty) | Pass | Telegram | "Some people did not understand the difference between the monthly rental price and the total move-in cost"; "I still had to explain the same information to different people." | Used Krisha.kz, OLX.kz and WhatsApp groups; scheduled viewings by phone or WhatsApp; sent a detailed cost breakdown before viewings. | Approx. 6,000 KZT on listing promotion | 15 days; 42 contacts; 12 viewings | None | H4: Not established; H5: Negative (no commitment) | ZT |

Target: at least 15 rows with Screener = Pass (at least 10 renters and 5 listers).

## Running totals (update after each interview)

| Measure | Count |
|---|---|
| Qualifying interviews | 7 |
| Renters | 2 |
| Listers | 5 |
| Excluded by screener | 0 |
| Commitments obtained | 5 |
