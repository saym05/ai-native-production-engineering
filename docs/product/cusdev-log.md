# Customer Development Log

- Issue: #9 (template). Add new records only after real interviews through a labelled Issue and linked PR.
- Requirement: 1.3, at least 15 qualifying interviews.
- Script: `cusdev-script.md`. Thresholds: `kill-criteria.md`.
- 2026-12-16 review (#148) counted 15 records. Original Pass labels and interviewer signals below are preserved as recorded. The [synthesis](cusdev-synthesis.md) applies the original screener and overrides conflicting labels for analysis.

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
| R-03 | 2026-12-16 | Renter (student) | Pass | In person | "The ad showed 160,000 KZT, but after calling I learned about a 100,000 KZT deposit and 30% agency fee"; "Two apartments were already rented when I arrived." | Found leads through TikTok and Threads roommate posts plus a graduating senior's referral; saved links with a roommate and asked for full move-in costs before visiting | Approx. 91,000 KZT per person per month (80,000 rent + 11,000 utilities); 50,000 deposit and 24,000 commission | 11 days; 19 landlords contacted; 5 apartments visited | Agreed to a 20-minute pilot test on 2026-12-18 and offered to introduce 2 renting classmates | H1: Positive; H2: Pending; H3: Positive; H5: Positive | AD |
| R-04 | 2026-12-16 | Renter (student) | Pass | In person | "deposit was not mentioned in the ad"; "agency asked 30% commission after viewing"; "old furniture did not match listing photos" | Searched Instagram pages and asked a local realtor recommended by relatives; asked for live video walkthroughs before visiting; compared total upfront cost and bus commute to university | Approx. 95,000 KZT per person per month (85,000 rent + 10,000 utilities); 50,000 deposit and 25,500 commission | 3 weeks; 16 landlords contacted; 5 apartments visited | Agreed to test the prototype on 2026-12-19 and share 1 classmate contact | H1: Positive; H2: Pending; H3: Positive; H5: Positive | AD |
| R-05 | 2026-12-16 | Renter (student) | Pass | In person | "landlord raised the rent during the call"; "heating and internet bills were excluded from the listed price"; "two units were already taken" | Checked campus notice boards, faculty WhatsApp groups and flyers on apartment entrances near the university; tracked listings in a shared Google Sheet with roommates | Approx. 72,000 KZT per person per month (64,000 rent + 8,000 utilities); 64,000 deposit, no commission | 12 days; 21 landlords contacted; 6 apartments visited | Agreed to join pilot testing and give feedback after moving checklists are ready | H1: Positive; H2: Negative; H3: Positive; H5: Positive [AD]
| R-06 | 2026-12-16 | Renter (student) | Pass | WhatsApp | "the owner forgot to mention a 70,000 KZT deposit until we met"; "after a conflict over minor wall scuffs, the landlord refused to return my deposit" | Took over a lease from a graduating friend in the same residential complex; compared utility bills from previous months; ended contact with the previous landlord following a deposit dispute | Current rent: approx. 88,000 KZT per person/month (79,000 rent + 9,000 utilities); previous tenancy: lost a 70,000 KZT security deposit; no commission | 9 days; 6 landlords contacted; 2 apartments visited | Agreed to a 15-minute follow-up call on 2026-12-20 | H1: Positive; H2: Deposit loss confirmed, budget impact pending; H3: Positive; H5: Positive | AD |
| R-07 | 2026-12-16 | Renter (student) | Pass | Telegram | "when we left home for winter break, the landlord still made us pay the full month's rent"; "just took time to agree on quiet hours with roommates" | Found a room through a university dorm waitlist chat and a cousin's recommendation; visited after evening classes | Approx. 58,000 KZT per person/month (52,000 rent + 6,000 utilities); no deposit, no commission; full rent paid during winter break | 18 days; 8 landlords contacted; 3 apartments visited | None | H1: Negative; H2: Negative; H3: Positive; H5: Negative | AD |
| R-08 | 2026-12-16 | Renter (student) | Pass | Phone call | "realtor asked 50,000 KZT upfront just to show the keys, so I walked away"; "two owners never showed up at the entrance" | Worked with a neighborhood agency office near the metro and checked local 2GIS reviews; tracked bus times to campus | Approx. 102,000 KZT per person/month (90,000 rent + 12,000 utilities); 45,000 deposit; avoided a 50,000 KZT agency fee by rejecting the offer | 24 days; 14 landlords contacted; 4 apartments visited | Agreed to join pilot testing and introduce 1 roommate | H1: Positive (provisional); H2: Positive; H3: Positive; H5: Positive | AD |
| R-09 | 2026-12-16 | Renter (student) | Pass | In person | "after an argument about move-out cleaning, the owner kept our 20,000 KZT deposit"; "only the kitchen stove was older than expected" | Answered a printed flyer on the department bulletin board; checked water pressure and heating in person; ended contact with the previous landlord after a deposit dispute | Current rent: approx. 65,000 KZT per person/month (utilities included); previous tenancy: lost a 20,000 KZT security deposit; no commission | 5 days; 2 landlords contacted; 1 apartment visited | None | H1: Negative; H2: Deposit loss confirmed, budget impact pending; H3: Negative; H5: Negative | AD |
| R-10 | 2026-12-16 | Renter (student) | Pass | Instagram DM | "winter heating added almost 18,000 KZT on top of what the owner told me"; "even while away on winter break, we had to pay full rent to keep the flat" | Found listings via local neighborhood reels on Instagram and a building residents' chat; asked owners for last winter's receipts | Approx. 96,000 KZT per person/month (78,000 rent + 18,000 winter utilities); 40,000 deposit, no commission; full rent paid during winter break | 15 days; 11 landlords contacted; 4 apartments visited | Agreed to test the cost calculator on 2026-12-21 | H1: Positive; H2: Negative; H3: Positive; H5: Positive | AD |

Target — 10 qualifying renters and 5 qualifying listers. Check S1–S4 and L1–L3 in [the script](cusdev-script.md).

## Seven-city review

17 December 2026 (#148). The catalogue expanded on 15 December (#119). The team confirmed eligibility in a group follow-up on 17 December. This is a retrospective assessment, with no new individual transcripts. The original interview rows above remain unchanged.

| Records | Rental market | Original geographic fit | Seven-city fit | Team confirmation |
|---|---|---|---|---|
| R-01, R-03 through R-10 | Almaty | Yes | Yes | S1, S3 and S4 confirmed |
| R-02 | Astana | Yes | Yes | S1, S3 and S4 confirmed |
| L-01 | Pavlodar | No | Yes | L1 and L3 confirmed |
| L-02 | Shymkent | No | Yes | L1 and L3 confirmed |
| L-03 | Karaganda | No | Yes | L1 and L3 confirmed |
| L-04 | Kaskelen | No | Yes | L1 and L3 confirmed |
| L-05 | Almaty | Yes | Yes | L1 and L3 confirmed |

The team confirmed that all ten students personally participated in a search for housing for at least one month within the six months before interview. All five listers let housing for at least one month within that same lookback period. No respondent was a team member, close friend or family member of the team. The cities above refer to the search or letting itself.

The expanded seven-city sample includes 15 qualifying interviews (10 renters and 5 listers). The original two-city sample includes 11 (10 renters and L-05). These are overlapping counts. Product onboarding is tracked separately.

Append dated follow-up evidence under the existing ID. Keep missing answers marked unknown and count each person once.

## Running totals for the original two-city study

| Measure | Count |
|---|---|
| Records | 15 |
| Eligible under original criteria | 11 (10 renters and L-05) |
| Renters | 10 |
| Listers | 5 |
| Outside L2 geography | 4 (L-01 through L-04) |
| H5 candidates | 6 clear renter commitments, plus R-05 conditional |
| Supplementary actions excluded | 3 lister reviews and 1 utility bill offer |
