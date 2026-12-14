# Demo script

One feature: compare flats by what they cost. 60 seconds on slide 7. All listings are invented and titled DEMO.

## Before the defense

1. Start Docker Desktop. It needs a minute after a reboot.
2. From the repository root run `.\start-turaq.ps1 -SeedDemo` once. It starts PostgreSQL, the API on port 8000 and the web app on port 5173, then creates 30 demo listings.
3. Do not pass `-SeedDemo` again on the same database. A second seed duplicates every card. After the first time use `.\start-turaq.ps1`.
4. Open http://localhost:5173, switch the language to English, stay signed out.
5. Rehearse the search once. With one seed on an empty database it returns exactly three cards. An older database returns more; the three below still appear.
6. Set the browser zoom to 80% (Ctrl and minus, twice). Cards now start with a photograph, so after Search scroll down until the three cards fill the screen. The photographs are illustrative, not of these flats. Close chat and mail windows.

## The 60 seconds

| Time | Action | Say |
|---|---|---|
| 0:00 | District `Almaly`, Max monthly total `320000`, Rooms `2`, sort stays "Monthly total, lowest first", press Search | "No login. I want two rooms in Almaly, at most 320 000 tenge a month, everything included." |
| 0:12 | Point at the first card | "The rent says 165 000. You would pay 190 000." |
| 0:25 | Point at the third card and its warning | "This owner did not state utilities. We mark the price as incomplete and do not show it as cheap." |
| 0:40 | Point at its move-in line | "Rent 225 000, but 562 500 on the first day: month, deposit and commission." |
| 0:52 | Stop | "That is the feature. Everything else exists to keep these numbers honest." |

Expected numbers, first to third card: totals 190 000, 220 000, 225 000 plus utilities; move-in 437 500, 512 500, 562 500 KZT.

Do not open sign-up, booking or the lister form. The brief asks for one feature.

## If it fails

| Problem | Do this | Time limit |
|---|---|---|
| Page does not load or search errors | Go back to slide 7 and narrate the screenshot; it shows the same three cards | Decide within 10 s |
| Wrong or extra cards | Use the screenshot; do not debug on stage | 10 s |
| Laptop or projector fails | Present `final_presentation.pdf` from another laptop; slide 7 has the screenshot | |

Say plainly that you are showing a screenshot taken on 2026-12-14 from the local app with invented data.

## After

`.\stop-turaq.ps1` stops the app.
