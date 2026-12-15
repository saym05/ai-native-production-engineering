# Demo script

One feature: compare flats by what they cost. 60 seconds on slide 7. All listings are invented and titled DEMO.

## Before the defense

1. Start Docker Desktop. It needs a minute after a reboot.
2. From the repository root run `docker compose --profile web up -d --build`. It serves the app on port 8080 with a database that holds only the 70 demo listings. Do not use `start-turaq.ps1` for the demo on the development laptop: its database still holds older test listings, so the cards would differ.
3. Running the command again is safe: it adds nothing that is already there.
4. Open http://localhost:8080, switch the language to English, stay signed out.
5. Rehearse the search once and check the three prices below.
6. Set the browser zoom to 80% (Ctrl and minus, twice). Cards now start with a photograph, so after Search scroll down until the three cards fill the screen. The photographs are illustrative, not of these flats, and the listing titles are in Russian. Close chat and mail windows.

## The 60 seconds

| Time | Action | Say |
|---|---|---|
| 0:00 | City `Almaty`, Max monthly total `320000`, sort stays "Monthly total, lowest first", press Search | "No login. I want a flat in Almaty, at most 320 000 tenge a month, everything included." |
| 0:12 | Point at the first card | "The rent says 230 000. You would pay 249 000." |
| 0:25 | Point at the third card and its warning | "This owner did not state utilities. We mark the price as incomplete and do not show it as cheap." |
| 0:40 | Point at its move-in line | "Rent 275 000, but 687 500 on the first day: month, deposit and commission." |
| 0:52 | Stop | "That is the feature. Everything else exists to keep these numbers honest." |

Expected numbers, first to third card: totals 249 000, 255 000, 275 000 plus utilities; move-in 479 000, 765 000, 687 500 KZT.

Do not open sign-up, booking or the lister form. The brief asks for one feature.

## If it fails

| Problem | Do this | Time limit |
|---|---|---|
| Page does not load or search errors | Go back to slide 7 and narrate the screenshot; it shows the same three cards | Decide within 10 s |
| Wrong or extra cards | Use the screenshot; do not debug on stage | 10 s |
| Laptop or projector fails | Present `final_presentation.pdf` from another laptop; slide 7 has the screenshot | |

Say plainly that you are showing a screenshot taken on 2026-12-15 from the local app with invented data.

## After

`docker compose --profile web stop` stops the app.
