"""Build presentation/final_presentation.pptx from deck_content.py + diagrams.py.

Native, editable PowerPoint objects only: text boxes, tables, rectangles, freeform
polylines with arrowheads. Speaker notes go into the notes pane.
Fonts: Calibri (ships with Office, renders true-to-width); the HTML deck uses Geist.
Run: python presentation/source/build_pptx.py
"""
from pathlib import Path
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from lxml import etree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import deck_content as C  # noqa: E402
import diagrams as D  # noqa: E402
from build import anchor, fmt_time, STATUS_LABEL  # noqa: E402

PX = 6350  # 1 CSS px on the 1920x1080 canvas = 6350 EMU (13.333 in wide)
FONT = "Calibri"
INK, INK2, INK3 = RGBColor(0x15, 0x17, 0x1C), RGBColor(0x4A, 0x50, 0x5C), RGBColor(0x5C, 0x63, 0x70)
LINE, LINE2 = RGBColor(0xD6, 0xDA, 0xE1), RGBColor(0xE6, 0xE9, 0xEE)
BG, WHITE = RGBColor(0xF5, 0xF6, 0xF8), RGBColor(0xFF, 0xFF, 0xFF)
ACCENT, WARN, WARN_SOFT = RGBColor(0x1F, 0x4F, 0xD1), RGBColor(0x9A, 0x34, 0x12), RGBColor(0xFD, 0xF0, 0xE8)


def px(v):
    return Emu(int(round(v * PX)))


def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor_=MSO_ANCHOR.TOP, name=None):
    """runs: str or list of paragraphs, each a str or list of (text, opts) tuples."""
    tb = slide.shapes.add_textbox(px(x), px(y), px(w), px(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor_
    paras = runs if isinstance(runs, list) else [runs]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for t, o in (para if isinstance(para, list) else [(para, {})]):
            r = p.add_run()
            r.text = t
            f = r.font
            f.name = FONT
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", bold)
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
    return tb


def box(slide, x, y, w, h, fill=WHITE, line=LINE, dash=False, width=1.25, name=None, rounded=True):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE, px(x), px(y), px(w), px(h))
    if rounded:
        shp.adjustments[0] = min(0.5, 6 / max(1, min(w, h)))
    if name:
        shp.name = name
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(width)
        if dash:
            shp.line.dash_style = 4  # MSO_LINE.DASH
    shp.shadow.inherit = False
    shp.text_frame.text = ""
    return shp


def chip(slide, x, y, status):
    label = STATUS_LABEL[status]
    w = 14 + len(label) * 9.6
    style = {
        "missing": (WARN_SOFT, WARN, True, WARN), "required": (None, INK3, False, INK2),
        "measured": (ACCENT, ACCENT, False, WHITE), "calculated": (None, ACCENT, False, ACCENT),
        "planned": (RGBColor(0xEE, 0xF0, 0xF3), None, False, INK2),
    }[status]
    b = box(slide, x, y, w, 30, fill=style[0], line=style[1], dash=style[2], width=1.5, name=f"chip {label}")
    tf = b.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name, r.font.size, r.font.bold, r.font.color.rgb = FONT, Pt(10.5), True, style[3]
    return w


def polyline(slide, pts, color=INK2, width=1.5, dash=None, arrow=True, name=None):
    (x0, y0), rest = pts[0], pts[1:]
    fb = slide.shapes.build_freeform(px(x0), px(y0), scale=1.0)
    fb.add_line_segments([(px(x), px(y)) for x, y in rest], close=False)
    shp = fb.convert_to_shape()
    if name:
        shp.name = name
    shp.fill.background()
    shp.line.color.rgb = color
    shp.line.width = Pt(width)
    if dash:
        shp.line.dash_style = dash
    shp.shadow.inherit = False
    if arrow:
        ln = shp.line._get_or_add_ln()
        tail = etree.SubElement(ln, qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "med")
        tail.set("len", "med")
    return shp


def frame(prs, s, i):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = BG
    text(slide, 96, 52, 1000, 30, C.SECTIONS[s["section"]], size=12, color=ACCENT, bold=True, name="Section")
    text(slide, 1624, 52, 200, 30, fmt_time(s["seconds"]), size=12, color=INK3, align=PP_ALIGN.RIGHT, name="Time budget")
    hline(slide, 96, 992, 1824)
    text(slide, 96, 1004, 1000, 30, C.PRODUCT_NAME or C.COURSE, size=11, color=INK3, name="Footer")
    text(slide, 1624, 1004, 200, 30, f"{i + 1} / {len(C.SLIDES)}", size=11, color=INK3, align=PP_ALIGN.RIGHT, name="Slide number")
    if s["layout"] != "title":
        text(slide, 96, 104, 1600, 84, s["title"], size=34, bold=True, name="Title")
        text(slide, 96, 196, 1500, 80, s["lead"], size=16, color=INK2, name="Lead")
    slide.notes_slide.notes_text_frame.text = s["notes"]
    return slide


def caption(slide, x, y, parts):
    """Inline row of caption text and status chips, laid out left to right."""
    for part in parts:
        if part in STATUS_LABEL:
            x += chip(slide, x, y - 4, part) + 16
        else:
            w = len(part) * 10.2
            text(slide, x, y, w + 10, 30, part, size=11, color=INK3)
            x += w + 14


def hline(slide, x1, y, x2, color=LINE2):
    ln = slide.shapes.add_connector(1, px(x1), px(y), px(x2), px(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(0.75)
    return ln


def checklist(slide, x, y, w, items, row=54):
    """Per-row chips only when statuses differ; otherwise one chip at the list heading."""
    same = len({st for _, st in items}) == 1
    if same:
        st = items[0][1]
        cw = 14 + len(STATUS_LABEL[st]) * 9.6
        text(slide, x + w - cw - 70, y - 36, 64, 30, f"All {len(items)}:", size=11, color=INK3, align=PP_ALIGN.RIGHT)
        chip(slide, x + w - cw, y - 40, st)
    for k, (label, st) in enumerate(items):
        yy = y + k * row
        if k:
            hline(slide, x, yy, x + w)
        text(slide, x, yy + 12, w - (0 if same else 200), 34, label, size=14, color=INK2 if same else INK)
        if not same:
            cw = 14 + len(STATUS_LABEL[st]) * 9.6
            chip(slide, x + w - cw, yy + 12, st)


def table(slide, x, y, w, h, data, col_w, header_size=11, size=13, first_bold=False):
    rows, cols = len(data), len(data[0])
    gt = slide.shapes.add_table(rows, cols, px(x), px(y), px(w), px(h))
    t = gt.table
    tblPr = gt._element.graphic.graphicData.tbl.tblPr
    style = tblPr.find(qn("a:tableStyleId"))
    if style is None:
        style = etree.SubElement(tblPr, qn("a:tableStyleId"))
    style.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"  # No Style, Table Grid
    for c, cw in enumerate(col_w):
        t.columns[c].width = px(cw)
    for r in range(rows):
        for c in range(cols):
            cell = t.cell(r, c)
            cell.fill.background()
            val = data[r][c]
            color, italic, bold = INK, False, (r == 0) or (first_bold and c == 0)
            if isinstance(val, tuple):
                val, opts = val
                color, italic, bold = opts.get("color", color), opts.get("italic", False), opts.get("bold", bold)
            cell.text = ""
            p = cell.text_frame.paragraphs[0]
            run = p.add_run()
            run.text = val
            run.font.name, run.font.size = FONT, Pt(header_size if r == 0 else size)
            run.font.bold, run.font.italic, run.font.color.rgb = bold, italic, (INK3 if r == 0 else color)
            cell.margin_left = cell.margin_right = Emu(60000)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    return gt


def diagram(slide, spec, ox, oy, scale, kind):
    nodes = {n[0]: n for n in spec["nodes"]}
    T = lambda p: (ox + p[0] * scale, oy + p[1] * scale)  # noqa: E731
    for g in spec.get("groups", []):
        gid, label, x, y, w, h = g
        fill = RGBColor(0xEE, 0xF1, 0xF6) if gid == "cluster" else RGBColor(0xF8, 0xF9, 0xFB)
        box(slide, *T((x, y)), w * scale, h * scale, fill=fill, line=INK3 if gid == "cluster" else LINE, name=f"group {label}")
        if gid in ("cluster", "ns_dev"):
            text(slide, *T((x + 14, y + 10)), 500, 24, label, size=10.5, color=INK2, bold=True)
        else:
            lx, ly = T((x + w - 14, y + h - 30))
            text(slide, lx - 300, ly, 300, 24, label, size=10.5, color=INK2, bold=True, align=PP_ALIGN.RIGHT)
    edges = spec["edges"]
    for edge in edges:
        if kind == "agent":
            pts, label, lxy, ek = edge
        else:
            (pts, ek), label, lxy = edge, "", None
        P = [T(anchor(p, nodes)) for p in pts]
        color = {"back": WARN, "gate": ACCENT, "req": ACCENT}.get(ek, INK2 if ek != "tel" else INK3)
        dash = {"branch": 7, "tel": 3}.get(ek)
        polyline(slide, P, color=color, width=2 if ek in ("gate", "req") else 1.5, dash=dash, name=f"edge {ek}")
        if label:
            lx, ly = T(lxy)
            al = PP_ALIGN.LEFT if ek == "branch" else PP_ALIGN.CENTER
            text(slide, lx - (0 if ek == "branch" else 110), ly - 18, 220, 24, label, size=10,
                 color=WARN if ek == "back" else ACCENT if ek == "gate" else INK2, align=al)
    for nid, label, sub, x, y, w, h in spec["nodes"]:
        X, Y = T((x, y))
        box(slide, X, Y, w * scale, h * scale, fill=WHITE, line=INK3, dash=True, width=1.25, name=f"node {label}")
        lines = ([[(label, {"bold": True, "size": 12.5}), (f"  {sub}", {"size": 9.5, "color": INK3})]] if h < 60 else
                 [[(label, {"bold": True, "size": 12.5})], [(sub, {"size": 9.5, "color": INK3})]])
        text(slide, X, Y, w * scale, h * scale, lines, align=PP_ALIGN.CENTER, anchor_=MSO_ANCHOR.MIDDLE, name=f"label {label}")


# ---------- slides ----------
def s_title(prs, s, i):
    sl = frame(prs, s, i)
    text(sl, 96, 270, 860, 30, f"{C.COURSE} · {C.DECK_TITLE}", size=13, color=INK2)
    text(sl, 96, 316, 880, 220, C.PRODUCT_NAME or "Product name pending", size=50, bold=True,
         color=INK, name="Product name")
    text(sl, 96, 566, 860, 60, C.VALUE_PROP or "One-line value proposition will come from the PRD.", size=17, color=INK2)
    for k, t in enumerate(C.TEAM):
        x, y = 96 + (k % 2) * 444, 650 + (k // 2) * 96
        hline(sl, x, y, x + 404, LINE)
        text(sl, x, y + 12, 404, 76, [[(t["role"], {"size": 11, "color": INK3})], [(t["name"] or "Name pending", {"size": 15, "bold": True, "color": INK if t["name"] else INK3})]])
    slot(sl, 1016, 326, 808, 420, s["visual_slot"])


def slot(sl, x, y, w, h, label):
    box(sl, x, y, w, h, fill=WHITE, line=LINE, dash=True, width=1.5, name="Placeholder slot")
    text(sl, x, y + h / 2 - 40, w, 30, label, size=13, color=INK3, align=PP_ALIGN.CENTER)
    chip(sl, x + w / 2 - 85, y + h / 2 + 4, "missing")


def s_problem(prs, s, i):
    sl = frame(prs, s, i)
    text(sl, 96, 300, 900, 34, "What this slide must prove", size=14, bold=True)
    checklist(sl, 96, 344, 940, s["checklist"])
    text(sl, 1100, 300, 500, 34, "Course tracks", size=14, bold=True)
    chip(sl, 1290, 300, "required")
    for k, (a, b) in enumerate(s["tracks"]):
        y = 350 + k * 200
        box(sl, 1100, y, 724, 180, fill=WHITE, line=LINE2)
        text(sl, 1126, y + 22, 672, 140, [[(a, {"bold": True, "size": 14})], [(b, {"size": 12.5, "color": INK2})]])


def s_scoreboard(prs, s, i):
    sl = frame(prs, s, i)
    data = [["Evidence", "Required", "Achieved"]]
    for label, req, ach, src in s["rows"]:
        data.append([f"{label}\n{src}", (req, {"bold": True}), (ach or "Missing evidence", {"color": WARN if not ach else INK, "italic": not ach})])
    table(sl, 96, 300, 1728, 600, data, [1100, 300, 328], size=14)


def s_architecture(prs, s, i):
    sl = frame(prs, s, i)
    slot(sl, 96, 300, 960, 600, s["visual_slot"])
    text(sl, 1120, 300, 700, 34, "Components to verify", size=14, bold=True)
    checklist(sl, 1120, 340, 704, s["checklist"], row=60)


def s_pipeline(prs, s, i):
    sl = frame(prs, s, i)
    sl.shapes.add_connector(1, px(96), px(300), px(1824), px(300)).line.color.rgb = INK
    for k, (a, b) in enumerate(s["pillars"]):
        x = 96 + k * 432
        text(sl, x + (0 if k == 0 else 24), 318, 400, 110, [[(a, {"bold": True, "size": 14})], [(b, {"size": 11.5, "color": INK2})]])
    diagram(sl, D.AGENT_GRAPH, 110, 470, 1.0, "agent")
    caption(sl, 96, 900, ["Reference graph, final-project-requirements.md section 2.3", "required", "Implemented graph", "missing"])


def s_skills(prs, s, i):
    sl = frame(prs, s, i)
    sl.shapes.add_connector(1, px(96), px(300), px(1824), px(300)).line.color.rgb = INK
    for k, (label, req, ach) in enumerate(s["counts"]):
        x = 96 + k * 576
        text(sl, x, 320, 540, 80, req, size=36, bold=True)
        text(sl, x, 404, 540, 34, label, size=13)
        text(sl, x, 446, 100, 30, "Achieved:", size=12, color=INK2)
        chip(sl, x + 104, 442, "missing")
    text(sl, 96, 540, 500, 34, "Required phone-to-DEV path", size=14, bold=True)
    chip(sl, 470, 538, "required")
    n = len(s["phone_flow"])
    w = (1728 - (n - 1) * 34) / n
    for k, step in enumerate(s["phone_flow"]):
        x = 96 + k * (w + 34)
        b = box(sl, x, 590, w, 104, fill=WHITE, line=LINE, name=f"step {step}")
        text(sl, x + 16, 590, w - 32, 104, step, size=13, bold=True, anchor_=MSO_ANCHOR.MIDDLE)
        if k < n - 1:
            polyline(sl, [(x + w + 4, 642), (x + w + 30, 642)], width=1.5)
    caption(sl, 96, 730, ["Proof needed: phone-triggered Issue, full run log, merged PR, DEV URL, phone screenshots.", "missing"])


def s_demo(prs, s, i):
    sl = frame(prs, s, i)
    slot(sl, 96, 300, 960, 600, "Live demo window, backup recording on standby")
    for k, (a, b) in enumerate(s["demo_rows"]):
        y = 300 + k * 84
        if k:
            hline(sl, 1120, y, 1824)
        text(sl, 1120, y + 16, 190, 60, a, size=12.5, bold=True, color=INK3)
        text(sl, 1320, y + 16, 504, 60, b, size=12.5)


def s_infra(prs, s, i):
    sl = frame(prs, s, i)
    diagram(sl, D.INFRA, 96, 290, 0.975, "infra")
    caption(sl, 96, 936, ["Every box is a course target", "required", "Proof for each box", "missing"])


def s_load(prs, s, i):
    sl = frame(prs, s, i)
    data = [["Target users"] + s["tiers"]]
    for m in s["metrics"]:
        data.append([m] + [("untested", {"color": INK3}) for _ in s["tiers"]])
    caption(sl, 96, 296, ["Results for all tiers:", "missing"])
    table(sl, 96, 340, 1300, 560, data, [480] + [820 / 7] * 7, header_size=13, size=12, first_bold=False)
    box(sl, 1444, 300, 380, 300, fill=WHITE, line=LINE2)
    text(sl, 1468, 324, 332, 260, [[("Little's Law", {"bold": True, "size": 14})], [("L = λ × W", {"size": 26, "bold": True})],
                                   [("Concurrent users = arrival rate × average session time. Values come from the test plan, not from this slide.", {"size": 12, "color": INK2})]])
    box(sl, 1444, 628, 380, 170, fill=WHITE, line=LINE2)
    text(sl, 1468, 652, 332, 60, [[("Main bottleneck", {"bold": True, "size": 14})], [("Before, fix, after:", {"size": 12, "color": INK2})]])
    chip(sl, 1468, 740, "missing")


BUILDERS = {
    "title": s_title, "problem": s_problem, "scoreboard": s_scoreboard, "architecture": s_architecture,
    "pipeline": s_pipeline, "skills": s_skills, "demo": s_demo, "infra": s_infra, "load": s_load,
}


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = px(1920), px(1080)
    prs.core_properties.title = f"{C.PRODUCT_NAME or C.COURSE} - {C.DECK_TITLE}"
    prs.core_properties.author = "Project team"
    for i, s in enumerate(C.SLIDES):
        BUILDERS[s["layout"]](prs, s, i)
    out = HERE.parent / "final_presentation.pptx"
    prs.save(out)
    print(f"{out.name} written, {len(prs.slides)} slides")


if __name__ == "__main__":
    main()
