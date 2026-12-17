"""Build the three-speaker defense pack from deck_content.py (the notes there are the speech).

Run from the repository root, after final_presentation.pdf is exported:
  python presentation/source/defense.py
Writes the speech (md + pdf), the Presenter Edition (pptx + pdf) and, in _defense_build/, the
extra PDFs for FINAL_EXPORT. Needs pymupdf, python-pptx, LibreOffice and source/node_modules.
"""

import html
import io
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pymupdf
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

SRC = Path(__file__).resolve().parent
P = SRC.parent
sys.path.insert(0, str(SRC))
import deck_content as C  # noqa: E402

OUT = SRC / "_defense_build"
OUT.mkdir(exist_ok=True)


def title(s):
    return s["title"] or "Turaq"


def mmss(n):
    return f"{n // 60}:{n % 60:02d}"


# speaker, key terms, how to advance, transition
META = {
    "s1": (1, "full monthly cost; tenge; before you call", "Click once when you finish the sentence.", "Go straight into the problem. No pause."),
    "s2": (1, "monthly total; move-in cost; students and newcomers; flagged, never zero", "Click after \"We never count it as zero.\"", "\"What do we know so far?\" opens the next slide."),
    "s3": (1, "15 interviews, 11 in scope; 6 of 10; 20 users, team-reported; 3 active", "Click as you say \"I'll hand over to Speaker 2\".", "HANDOFF to Speaker 2. Speaker 2 is already standing."),
    "s4": (2, "OpenAPI contract; PgBouncer; unique index; circuit breaker", "Click after \"the listing still works.\"", "Next: how we built this."),
    "s5": (2, "specification, context, loop engineering; skills; CI; 438 tests", "Click after \"four hundred thirty-eight tests pass.\"", "\"The fourth practice is graph engineering.\""),
    "s6": (2, "state graph; code decides the next step; sandbox; human gate", "Click as you say \"Speaker 3 will now show you\".", "HANDOFF to Speaker 3. Speaker 3 takes the laptop."),
    "s7": (3, "260 + 19 = 279 a month; + 260 + 260 = 799 to move in; demonstration data", "Switch to the browser at once. Come back to the deck at 0:55 and click to slide 8.", "\"What you just saw runs on...\""),
    "s8": (3, "VPS, Docker Compose; Kubernetes on a laptop; OpenTelemetry; 70 of 70; rollback", "Click after \"in a cloud.\"", "\"Finally, load.\""),
    "s9": (3, "7 tiers, 3 pass, 4 fail; p95; CPU from 25K; 80% to 0%", "Do not click. Stay on this slide for Q&A.", "Close: \"Thank you, we're happy to take your questions.\""),
}
DEMO = [
    "Before the defense: open https://turaq.com.kz in a second tab, click English, zoom the browser to 125%.",
    "0:00  City: Almaty. Max monthly total: 320000. Sort by: Monthly total, highest first. Press Search.",
    "0:15  Open the first flat (1 room, 37 m2, Nauryzbay). Direct link if needed: turaq.com.kz/listings/14",
    "0:25  Point at Rent 260 000, then Utilities 19 000, then Monthly total 279 000.",
    "0:35  Point at Deposit 260 000, then Commission 260 000.",
    "0:45  Point at Move-in cost 799 000. Say the three-times line. Say the listings are demonstration data.",
    "0:55  Switch back to the deck, slide 8.",
    "If anything takes more than 10 seconds: stop, and narrate the screenshot on slide 7.",
    "Do not sort lowest first: the public site currently has test listings with nonsense titles at the low end.",
]
OWNERS = {1: "Product, problem and validation", 2: "Architecture and AI-native development", 3: "Demo, infrastructure and results"}


def speaker_slides(n):
    return [(i, s) for i, s in enumerate(C.SLIDES, 1) if META[s["id"]][0] == n]


def schedule():
    rows = ["| Speaker | Slides | Section | Speaking time |", "|---|---|---|---|"]
    for n in (1, 2, 3):
        ss = speaker_slides(n)
        rows.append(f"| Speaker {n} | {ss[0][0]} to {ss[-1][0]} | {OWNERS[n]} | {mmss(sum(s['seconds'] for _, s in ss))} |")
    rows.append(f"| **Total** | 9 slides | plus 20 s for handoffs | **{mmss(C.TOTAL_SECONDS)}** + 0:20 = **{mmss(C.TOTAL_SECONDS + 20)}** |")
    return "\n".join(rows)


def speech(lang):
    en = lang in ("both", "en")
    ru = lang in ("both", "ru")
    head = {"both": "Turaq: defense speech for three speakers", "en": "Turaq: complete defense speech", "ru": "Turaq: объяснение речи на русском"}[lang]
    out = [f"# {head}\n", schedule(), ""]
    t = 0
    for i, s in enumerate(C.SLIDES, 1):
        sp, terms, advance, nxt = META[s["id"]]
        if i == 1 or META[C.SLIDES[i - 2]["id"]][0] != sp:
            out.append(f"\n## Speaker {sp}: {OWNERS[sp]}\n")
        out.append(f"### Slide {i}. {title(s)}  ({mmss(t)} to {mmss(t + s['seconds'])}, {s['seconds']} s)\n")
        if en:
            out.append(s["notes"] + "\n")
        if ru:
            out.append(("**По-русски:** " if en else "") + s["notes_ru"] + "\n")
        if en:
            if s["id"] == "s7":
                out.append("**Actions during the demo**\n\n" + "\n".join(f"- {x}" for x in DEMO) + "\n")
            out.append(f"*Advance: {advance} Next: {nxt}*\n")
        t += s["seconds"]
    return "\n".join(out)


def assignment():
    out = ["# Turaq: speaker assignment\n", schedule(), ""]
    for n in (1, 2, 3):
        out.append(f"\n## Speaker {n}: {OWNERS[n]}\n\nName: ______________________\n")
        for i, s in speaker_slides(n):
            out.append(f"- **Slide {i}, {title(s)}** ({s['seconds']} s). Remember: {META[s['id']][1]}. {META[s['id']][3]}")
    out.append("""
## Timed rehearsal, about 25 minutes

1. **Read-through (8 min).** Each person reads their part aloud from the Presenter Edition. Mark words you stumble on and replace them with your own.
2. **Full run with a stopwatch (7 min).** One phone on the table running a timer, the real laptop, the real demo. Do not stop for mistakes.
3. **Check the three marks.** Speaker 2 should start by 2:15 and Speaker 3 by 4:30. The last sentence should end by 6:50.
4. **If you are over,** Speaker 1 drops the unit-economics sentence on slide 3, then Speaker 2 drops the custom-skills sentence on slide 5. Never cut the demo's move-in number or the failed load tiers.
5. **Failure run (3 min).** Turn the Wi-Fi off and do slide 7 from the screenshot.
6. **Questions (4 min).** One person asks five questions from the Q&A sheet at random; answers stay under 20 seconds.

Timings are planned from word counts. They have not been measured with your voices.""")
    return "\n".join(out)


def md_to_html(md):
    out, in_table, in_list = [], False, False

    def inline(x):
        x = html.escape(x, quote=False)
        x = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", x)
        x = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", x)
        return re.sub(r"`([^`]+)`", r"<code>\1</code>", x)

    for line in md.split("\n"):
        is_row = line.startswith("|")
        is_item = bool(re.match(r"(- |\d+\. )", line))
        if in_table and not is_row:
            out.append("</table>"); in_table = False
        if in_list and not is_item:
            out.append("</ul>"); in_list = False
        if is_row:
            if re.match(r"^\|[-| ]+\|$", line):
                continue
            tag = "td" if in_table else "th"
            if not in_table:
                out.append("<table>"); in_table = True
            out.append("<tr>" + "".join(f"<{tag}>{inline(c.strip())}</{tag}>" for c in line.strip("|").split("|")) + "</tr>")
        elif is_item:
            if not in_list:
                out.append("<ul>"); in_list = True
            out.append("<li>" + inline(re.sub(r"^(- |\d+\. )", "", line)) + "</li>")
        elif line.startswith("#"):
            n = len(line) - len(line.lstrip("#"))
            out.append(f"<h{n}>{inline(line.lstrip('# '))}</h{n}>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    if in_table:
        out.append("</table>")
    if in_list:
        out.append("</ul>")
    css = """@page{size:A4;margin:16mm 17mm}body{font:11.5pt/1.5 'Segoe UI',Arial,sans-serif;color:#1f1a16}
    h1{font-size:21pt;line-height:1.2;margin:0 0 12px}h2{font-size:14.5pt;color:#4a3224;margin:22px 0 6px;break-after:avoid}
    h3{font-size:11.5pt;margin:16px 0 4px;break-after:avoid;color:#4a3224}p{margin:5px 0}li{margin:4px 0}
    table{border-collapse:collapse;width:100%;font-size:10pt}th,td{border:1px solid #d9cfc1;padding:5px 7px;text-align:left}th{background:#ece5d9}
    code{font-family:Consolas,monospace;font-size:10pt}"""
    return f"<!doctype html><meta charset='utf-8'><style>{css}</style>" + "\n".join(out)


def pdfs(jobs):
    js = ["import { chromium } from 'playwright';", "const b = await chromium.launch(); const p = await b.newPage();"]
    for md, dest in jobs:
        h = OUT / (dest.stem + ".html")
        h.write_text(md_to_html(md), encoding="utf-8")
        js.append(f"await p.goto({h.as_uri()!r}); await p.pdf({{ path: {dest.as_posix()!r}, preferCSSPageSize: true }});")
    js.append("await b.close();")
    runner = SRC / "_defense_pdf.mjs"
    runner.write_text("\n".join(js), encoding="utf-8")
    subprocess.run(["node", str(runner)], check=True, cwd=SRC)
    runner.unlink()


INK, MUTED, BROWN = RGBColor(0x1F, 0x1A, 0x16), RGBColor(0x62, 0x56, 0x4B), RGBColor(0x4A, 0x32, 0x24)
BG = RGBColor(0xF4, 0xF0, 0xE9)


def presenter():
    previews = []
    doc = pymupdf.open(P / "final_presentation.pdf")
    assert len(doc) == len(C.SLIDES) == 9
    for i, page in enumerate(doc, 1):
        path = OUT / f"slide-{i}.png"
        z = 1600 / page.rect.width
        page.get_pixmap(matrix=pymupdf.Matrix(z, z)).save(path)
        previews.append(path)

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    def page():
        sl = prs.slides.add_slide(prs.slide_layouts[6])
        f = sl.background.fill
        f.solid(); f.fore_color.rgb = BG
        return sl

    def text(sl, x, y, w, h, runs):
        tf = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame
        tf.word_wrap = True
        for k, (t, size, color, bold, gap) in enumerate(runs):
            para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
            para.space_before = Pt(gap)
            r = para.add_run()
            r.text = t
            r.font.size, r.font.color.rgb, r.font.bold, r.font.name = Pt(size), color, bold, "Calibri"

    sl = page()
    text(sl, 0.8, 0.7, 11.7, 6, [("Turaq: Presenter Edition", 40, INK, True, 0),
        ("Internal. For the three speakers. The instructors see the official deck.", 20, MUTED, False, 8),
        *[(f"Speaker {n}   slides {speaker_slides(n)[0][0]} to {speaker_slides(n)[-1][0]}   {OWNERS[n]}   {mmss(sum(s['seconds'] for _, s in speaker_slides(n)))}", 22, BROWN, True, 26) for n in (1, 2, 3)],
        (f"Speech {mmss(C.TOTAL_SECONDS)} + 0:20 for handoffs = {mmss(C.TOTAL_SECONDS + 20)}. Then 3 minutes of questions.", 20, INK, False, 34),
        ("Each slide has two pages here: what it looks like and what to do, then the exact words.", 18, MUTED, False, 10)])
    for i, s in enumerate(C.SLIDES, 1):
        sp, terms, advance, nxt = META[s["id"]]
        sl = page()
        text(sl, 0.5, 0.3, 12.3, 0.8, [(f"Slide {i} / 9   Speaker {sp}   {s['seconds']} s   {title(s)}", 24, INK, True, 0)])
        sl.shapes.add_picture(str(previews[i - 1]), Inches(0.5), Inches(1.2), width=Inches(7.55))
        side = [("Key terms", 15, MUTED, True, 0), (terms, 18, INK, False, 3),
                ("Advance the slide", 15, MUTED, True, 20), (advance, 18, INK, False, 3),
                ("Transition", 15, MUTED, True, 20), (nxt, 18, BROWN, True, 3)]
        text(sl, 8.4, 1.15, 4.5, 5.6, side)
        if s["id"] == "s7":
            text(sl, 0.5, 5.6, 7.6, 1.6, [("Live demo: full click-by-click instructions are on the next page.", 17, BROWN, True, 0)])
        sl.notes_slide.notes_text_frame.text = s["notes"]
        sl = page()
        demo = s["id"] == "s7"
        size = 19 if demo else 25
        text(sl, 0.7, 0.35, 11.9, 0.6, [(f"Slide {i}   Speaker {sp}   say this ({s['seconds']} s)", 18, MUTED, True, 0)])
        runs = [(s["notes"], size, INK, False, 0)]
        if demo:
            runs += [("Actions", 16, MUTED, True, 10)] + [(x, 14, BROWN, False, 2) for x in DEMO]
        text(sl, 0.7, 1.0, 11.9, 6.3, runs)
        sl.notes_slide.notes_text_frame.text = s["notes"]
    out = P / "presenter_edition.pptx"
    prs.save(out)
    soffice = shutil.which("soffice") or "C:/Program Files/LibreOffice/program/soffice.exe"
    subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(P), str(out)], check=True, capture_output=True)


both = speech("both")
(P / "defense_speech_3_speakers.md").write_text(both, encoding="utf-8")
(P / "speaker-notes-en.md").write_text(speech("en"), encoding="utf-8")
(P / "speaker-notes-ru.md").write_text(speech("ru"), encoding="utf-8")
(P / "team-speaking-plan.md").write_text(assignment(), encoding="utf-8")
pdfs([
    (both, P / "defense_speech_3_speakers.pdf"),
    (speech("en"), OUT / "Turaq_Complete_Speech_EN.pdf"),
    (speech("ru"), OUT / "Turaq_Speech_Explanation_RU.pdf"),
    (assignment(), OUT / "Turaq_Speaker_Assignment.pdf"),
    (io.open(P / "defense_qa_3_speakers.md", encoding="utf-8").read(), OUT / "Turaq_Professor_QA.pdf"),
    ("# Turaq: live demo instructions\n\n" + "\n".join(f"- {x}" for x in DEMO), OUT / "Demo_Instructions.pdf"),
])
presenter()
for f in sorted([*OUT.glob("*.pdf"), P / "defense_speech_3_speakers.pdf", P / "presenter_edition.pdf"]):
    print(f.name, len(pymupdf.open(f)), "pages")
