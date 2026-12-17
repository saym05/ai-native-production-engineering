"""Write speaker-notes-en.md, speaker-notes-ru.md and team-speaking-plan.md from deck_content.py.

Run from the repository root:  python presentation/source/notes.py
"""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(HERE))
import deck_content as C  # noqa: E402
from build import fmt_time  # noqa: E402

TITLES = {"s1": "Turaq (title)"}
# Which role speaks which slide. Change here if the team splits the talk differently.
SPEAKERS = {
    "s1": "Product & Growth", "s2": "Product & Growth", "s3": "Product & Growth",
    "s4": "Full-Stack & API", "s5": "AI & Agent Systems", "s6": "AI & Agent Systems",
    "s7": "Full-Stack & API", "s8": "Platform, SRE & Load", "s9": "Platform, SRE & Load",
}
NAMES = {t["role"]: t["name"] or "To confirm" for t in C.TEAM}


def title(s):
    return s["title"] or TITLES[s["id"]]


def notes(key, head):
    out = [head, ""]
    start = 0
    for n, s in enumerate(C.SLIDES, 1):
        out += [f"## Slide {n}. {title(s)}",
                "",
                f"{fmt_time(start)} to {fmt_time(start + s['seconds'])} ({s['seconds']} s), {SPEAKERS[s['id']]}. "
                f"{len(s[key].split())} words.",
                "", s[key], ""]
        start += s["seconds"]
    return "\n".join(out)


def plan():
    rows, start = [], 0
    for n, s in enumerate(C.SLIDES, 1):
        role = SPEAKERS[s["id"]]
        rows.append(f"| {fmt_time(start)} to {fmt_time(start + s['seconds'])} | {n}. {title(s)} | {role} | {NAMES[role]} |")
        start += s["seconds"]
    per = {}
    for s in C.SLIDES:
        per[SPEAKERS[s["id"]]] = per.get(SPEAKERS[s["id"]], 0) + s["seconds"]
    total = "\n".join(f"| {r} | {NAMES[r]} | {fmt_time(v)} |" for r, v in per.items())
    return f"""# Team speaking plan

7 minutes, strict cutoff. Planned talk {fmt_time(C.TOTAL_SECONDS)}, which leaves {420 - C.TOTAL_SECONDS} s for handovers and a slow demo. The plan has not been rehearsed by people.

Names are not known to the repository. Put them into `TEAM` in `presentation/source/deck_content.py` and rerun the build scripts.

| Time | Slide | Role | Speaker |
|---|---|---|---|
""" + "\n".join(rows) + f"""

| Role | Speaker | Talk time |
|---|---|---|
{total}

## Rules for the day

- One person drives the slides and the demo laptop. Speakers do not touch it during handovers.
- At 5:25 the infrastructure part must start. If the demo is late, switch to slide 7 and narrate the screenshot.
- At 6:30 go to the last sentence of slide 9, whatever is left.
- Q&A is 3 minutes and questions go to each person. Everyone prepares their own block in `professor-questions.md`.
"""


(OUT / "speaker-notes-en.md").write_text(notes("notes", "# Speaker notes (English)\n\nThe same text is in the PPTX notes pane. Numbers and their sources are in `audit/evidence-register.md`."), encoding="utf-8", newline="\n")
(OUT / "speaker-notes-ru.md").write_text(notes("notes_ru", "# Speaker notes (Russian)\n\nA translation of the English notes for preparation. Not reviewed by a native speaker."), encoding="utf-8", newline="\n")
(OUT / "team-speaking-plan.md").write_text(plan(), encoding="utf-8", newline="\n")
for s in C.SLIDES:
    print(s["id"], s["seconds"], len(s["notes"].split()), len(s["notes_ru"].split()))
