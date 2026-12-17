"""Build presentation/final_presentation.pptx from deck_content.py + diagrams.py.

Native, editable PowerPoint objects: text boxes, tables, shapes, one bar chart, and
freeform polylines with arrowheads. The app and Grafana screenshots are pictures.
Speaker notes go into the notes pane.
Fonts: Calibri (ships with Office, renders true-to-width); the HTML deck uses Geist.
Run: python presentation/source/build_pptx.py
"""
from pathlib import Path
import sys

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt
from lxml import etree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import deck_content as C  # noqa: E402
import diagrams as D  # noqa: E402
from build import anchor, fmt_time, fmt_pct  # noqa: E402

PX = 6350  # 1 CSS px on the 1920x1080 canvas = 6350 EMU (13.333 in wide)
FONT = "Calibri"
INK, INK2, INK3 = RGBColor(0x1F, 0x1A, 0x16), RGBColor(0x4D, 0x43, 0x3A), RGBColor(0x62, 0x56, 0x4B)
LINE, LINE2 = RGBColor(0xD9, 0xCF, 0xC1), RGBColor(0xE6, 0xDE, 0xD2)
BG, WHITE = RGBColor(0xF4, 0xF0, 0xE9), RGBColor(0xFF, 0xFF, 0xFF)
ACCENT, WARN, WARN_SOFT = RGBColor(0x4A, 0x32, 0x24), RGBColor(0x9A, 0x34, 0x12), RGBColor(0xFD, 0xF0, 0xE8)
MUTED = RGBColor(0xED, 0xE7, 0xDC)
ASSETS = HERE.parent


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


def chip_width(status):
    return 26 + len(C.STATUS_LABEL[status]) * 10


def chip(slide, x, y, status):
    label = C.STATUS_LABEL[status]
    w = chip_width(status)
    fill, line, dash, color = {
        "measured": (ACCENT, None, False, WHITE),
        "calculated": (None, ACCENT, False, ACCENT),
        "tested": (None, ACCENT, False, ACCENT),
        "partial": (WARN_SOFT, WARN, False, WARN),
        "reported": (WARN_SOFT, WARN, False, WARN),
        "missing": (WARN_SOFT, WARN, True, WARN),
        "notbuilt": (WARN_SOFT, WARN, True, WARN),
        "required": (None, INK3, False, INK2),
    }.get(status, (MUTED, None, False, INK))
    b = box(slide, x, y, w, 28, fill=fill, line=line, dash=dash, width=1, name=f"chip {label}")
    inside(b, [[(label, {"size": 10, "bold": True, "color": color})]])
    return w


def inside(shape, runs, align=PP_ALIGN.CENTER, size=12, color=INK):
    """Put editable text into a shape."""
    tf = shape.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, para in enumerate(runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        for t, o in para:
            r = p.add_run()
            r.text = t
            f = r.font
            f.name, f.size, f.bold = FONT, Pt(o.get("size", size)), o.get("bold", False)
            f.color.rgb = o.get("color", color)


def hline(slide, x1, y, x2, color=LINE, width=0.75):
    ln = slide.shapes.add_connector(1, px(x1), px(y), px(x2), px(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    return ln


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
    slide = prs.slides.add_slide(prs.slide_layouts[6] if s["layout"] == "title" else prs.slide_layouts[5])
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = BG
    text(slide, 96, 52, 1000, 30, C.SECTIONS[s["section"]], size=12, color=ACCENT, bold=True, name="Section")
    text(slide, 1624, 52, 200, 30, fmt_time(s["seconds"]), size=12, color=INK3, align=PP_ALIGN.RIGHT, name="Time budget")
    hline(slide, 96, 992, 1824, LINE2)
    text(slide, 96, 1006, 1000, 30, f"{C.PRODUCT_NAME} · {C.COURSE}", size=11, color=INK3, name="Footer")
    text(slide, 1624, 1006, 200, 30, f"{i + 1} / {len(C.SLIDES)}", size=11, color=INK3, align=PP_ALIGN.RIGHT, name="Slide number")
    if s["layout"] != "title":
        # a real title placeholder, so outline view and screen readers get slide titles
        t = slide.shapes.title
        t.left, t.top, t.width, t.height = px(96), px(100), px(1728), px(76)
        tf = t.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.word_wrap = True
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.text = s["title"]
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        p.font.name, p.font.size, p.font.bold, p.font.color.rgb = FONT, Pt(32), True, INK
        x = 96
        if s.get("lead_status"):
            x += chip(slide, x, 194, s["lead_status"]) + 16
        if s.get("lead"):
            text(slide, x, 192, 1824 - x, 70, s["lead"], size=15, color=INK2, name="Lead")
    slide.notes_slide.notes_text_frame.text = s["notes"]
    return slide


def table(slide, x, y, data, col_w, row_h, size=12, header_size=10.5, aligns=None, name=None):
    rows, cols = len(data), len(data[0])
    gt = slide.shapes.add_table(rows, cols, px(x), px(y), px(sum(col_w)), px(row_h * rows))
    if name:
        gt.name = name
    t = gt.table
    tblPr = gt._element.graphic.graphicData.tbl.tblPr
    tblPr.set("bandRow", "0")
    tblPr.set("firstRow", "1")
    style = tblPr.find(qn("a:tableStyleId"))
    if style is None:
        style = etree.SubElement(tblPr, qn("a:tableStyleId"))
    style.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # No Style, No Grid
    for c, cw in enumerate(col_w):
        t.columns[c].width = px(cw)
    for r in range(rows):
        t.rows[r].height = px(row_h)
        for c in range(cols):
            cell = t.cell(r, c)
            val, opts = data[r][c] if isinstance(data[r][c], tuple) else (data[r][c], {})
            cell.margin_left = cell.margin_right = px(8)
            cell.margin_top = cell.margin_bottom = px(4)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = aligns[c] if aligns else PP_ALIGN.LEFT
            run = p.add_run()
            run.text = val
            f = run.font
            f.name, f.size = FONT, Pt(header_size if r == 0 else size)
            f.bold = opts.get("bold", r == 0 or c == 0)
            f.color.rgb = opts.get("color", INK3 if r == 0 else INK)
            if opts.get("fill"):
                cell.fill.solid()
                cell.fill.fore_color.rgb = opts["fill"]
            else:
                cell.fill.background()
            border(cell, bottom=INK if r == 0 else LINE2)
    return gt


def border(cell, bottom):
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        ln = etree.Element(qn(tag), w="9525")
        if tag == "a:lnB":
            fill = etree.SubElement(ln, qn("a:solidFill"))
            etree.SubElement(fill, qn("a:srgbClr"), val=str(bottom))
        else:
            etree.SubElement(ln, qn("a:noFill"))
        # borders must precede the cell fill in a:tcPr
        tcPr.insert(("a:lnL", "a:lnR", "a:lnT", "a:lnB").index(tag), ln)


def picture(slide, rel, x, y, w, alt):
    pic = slide.shapes.add_picture(str(ASSETS / rel), px(x), px(y), width=px(w))
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    pic.line.color.rgb = LINE
    pic.line.width = Pt(0.75)
    return pic


def diagram(slide, spec, ox, oy, scale):
    nodes = {n[0]: n for n in spec["nodes"]}

    def T(p):
        return ox + p[0] * scale, oy + p[1] * scale

    for gid, label, x, y, w, h in spec.get("groups", []):
        missing = gid == "missing"
        box(slide, *T((x, y)), w * scale, h * scale, fill=None if missing else RGBColor(0xEC, 0xE5, 0xD9),
            line=WARN if missing else INK3, dash=missing, name=f"group {label}")
        gx, gy = T((x + 16, y + 10))
        text(slide, gx, gy, 600, 26, label, size=10.5, color=WARN if missing else INK2, bold=True)
    for pts, kind, label, lxy in spec["edges"]:
        P = [T(anchor(p, nodes)) for p in pts]
        color = {"back": WARN, "gate": ACCENT, "branch": INK3}.get(kind, INK2)
        polyline(slide, P, color=color, width=2 if kind == "gate" else 1.25,
                 dash=7 if kind == "branch" else None, name=f"edge {kind}")
        if label:
            lx, ly = T(lxy)
            text(slide, lx - 140, ly - 18, 280, 24, label, size=10,
                 color=WARN if kind == "back" else INK2, align=PP_ALIGN.CENTER)
    for nid, label, sub, x, y, w, h, state in spec["nodes"]:
        fill, line, dash, fg, fg2 = {
            "built": (WHITE, INK, False, INK, INK3),
            "unrun": (MUTED, INK3, True, INK, INK2),
            "notbuilt": (WARN_SOFT, WARN, True, WARN, WARN),
        }[state]
        b = box(slide, *T((x, y)), w * scale, h * scale, fill=fill, line=line, dash=dash, width=1, name=f"node {label}")
        if dash and state == "unrun":
            b.line.dash_style = 3  # round dot, as in the HTML legend
        inside(b, [[(label, {"bold": True, "size": 11.5, "color": fg})], [(sub, {"size": 10, "color": fg2})]])


# ---------- slides ----------
def s_title(prs, s, i):
    sl = frame(prs, s, i)
    text(sl, 96, 234, 1000, 30, f"{C.COURSE} · {C.DECK_TITLE}", size=13, color=INK2)
    text(sl, 96, 276, 900, 130, C.PRODUCT_NAME, size=60, bold=True, name="Product name")
    text(sl, 96, 432, 900, 110, C.VALUE_PROP, size=17, color=INK2)
    text(sl, 96, 550, 900, 30, C.TRACK, size=12, color=INK3)
    for k, t in enumerate(C.TEAM):
        x, y = 96 + (k % 2) * 468, 630 + (k // 2) * 100
        hline(sl, x, y, x + 440)
        text(sl, x, y + 12, 440, 28, t["role"], size=11, color=INK3)
        text(sl, x, y + 44, 440, 34, t["name"] or C.NAME_BLANK, size=14, color=INK if t["name"] else INK3,
             name=f"Team name - {t['role']}")
    picture(sl, s["shot"], 1384, 170, 440,
            "Demo listing card: monthly total 275 000 KZT plus unknown utilities, move-in cost 687 500 KZT")
    w = chip_width("demo")
    text(sl, 1100, 850, 724 - w - 14, 30, s["shot_caption"], size=11, color=INK3, align=PP_ALIGN.RIGHT)
    chip(sl, 1824 - w, 847, "demo")


def s_problem(prs, s, i):
    sl = frame(prs, s, i)
    hline(sl, 96, 300, 1824, INK, 1)
    for k, (name, formula, note) in enumerate(s["formula"]):
        x = 96 + k * 736
        text(sl, x, 322, 700, 28, name, size=12, color=ACCENT, bold=True)
        text(sl, x, 356, 990, 44, formula, size=20, bold=True)
        text(sl, x, 406, 700, 28, note, size=12, color=INK2)
    data = [list(s["competitors_head"])] + [list(r) for r in s["competitors"]]
    table(sl, 96, 468, data, [200, 870], 60, name="Alternatives")
    box(sl, 1210, 468, 614, 230, fill=WHITE, line=LINE2)
    text(sl, 1238, 492, 558, 34, s["prompt_title"], size=13, bold=True)
    text(sl, 1238, 538, 558, 150, s["prompt_text"], size=12, color=INK2)
    text(sl, 96, 872, 1728, 30, s["origin"], size=11, color=INK3)


def s_scoreboard(prs, s, i):
    sl = frame(prs, s, i)
    data = [list(s["head"])]
    for label, target, achieved, status in s["rows"]:
        warn = {"color": WARN, "bold": True} if status == "missing" else {"bold": True}
        data.append([(label, {"bold": False}), (target, {"bold": True}), (achieved, warn),
                     (C.STATUS_LABEL[status], {"color": WARN if status == "missing" else ACCENT, "bold": True})])
    table(sl, 96, 290, data, [500, 150, 390, 140], 66, name="Validation scoreboard")
    box(sl, 1324, 290, 500, 594, fill=WHITE, line=LINE2)
    text(sl, 1352, 316, 444, 34, s["side_title"], size=14, bold=True)
    text(sl, 1352, 368, 444, 500, [[(f"• {x}", {})] for x in s["side"]], size=13, color=INK2)
    for p in sl.shapes[-1].text_frame.paragraphs:
        p.space_after = Pt(10)


def s_architecture(prs, s, i):
    sl = frame(prs, s, i)
    diagram(sl, D.APP, 96, 320, 1.0)
    text(sl, 96, 890, 1728, 34, s["caption"], size=11, color=INK3)


def s_process(prs, s, i):
    sl = frame(prs, s, i)
    w = (1728 - 6 * 28) / 7
    for k, (a, b) in enumerate(s["steps"]):
        x = 96 + k * (w + 28)
        box(sl, x, 290, w, 210, fill=WHITE, line=LINE2)
        text(sl, x + 16, 310, w - 26, 34, a, size=12, bold=True)
        text(sl, x + 16, 352, w - 28, 140, b, size=11, color=INK2)
        if k < 6:
            hline(sl, x + w + 4, 395, x + w + 24, INK3, 1)
    hline(sl, 96, 548, 1824, INK, 1)
    for k, (big, what) in enumerate(s["stats"]):
        x = 96 + k * 432
        text(sl, x + (0 if k == 0 else 24), 568, 390, 76, big, size=34, bold=True)
        text(sl, x + (0 if k == 0 else 24), 652, 390, 34, what, size=13, color=INK2)
    text(sl, 96, 740, 1728, 34, s["skills_line"], size=13)
    text(sl, 96, 794, 1728, 30, s["caption"], size=11, color=INK3)


def s_orchestrator(prs, s, i):
    sl = frame(prs, s, i)
    diagram(sl, D.AGENT_GRAPH, 96, 276, 1.0)
    for k, (title, body, status) in enumerate(s["facts"]):
        x, y = 96 + (k % 3) * 592, 730 + (k // 3) * 122
        hline(sl, x, y, x + 544, LINE2)
        tw = len(title) * 11.5 + 18
        text(sl, x, y + 14, tw, 30, title, size=12.5, bold=True)
        chip(sl, x + tw, y + 13, status)
        text(sl, x, y + 50, 544, 66, body, size=11.5, color=INK2)


def s_demo(prs, s, i):
    sl = frame(prs, s, i)
    for k, (a, b) in enumerate(s["steps"]):
        x = 96 + k * 586
        hline(sl, x, 272, x + 556, INK, 1)
        text(sl, x, 284, 36, 48, str(k + 1), size=20, bold=True, color=ACCENT)
        text(sl, x + 44, 288, 512, 30, a, size=13, bold=True)
        text(sl, x + 44, 322, 512, 30, b, size=12, color=INK2)
    picture(sl, s["shot"], 264, 374, 1392,
            "Three demo listings in Almaty sorted by monthly total, each with its move-in cost")
    w = chip_width("demo")
    chip(sl, 96, 935, "demo")
    text(sl, 96 + w + 14, 938, 1600, 30, s["shot_caption"], size=11, color=INK3)


def s_infra(prs, s, i):
    sl = frame(prs, s, i)
    diagram(sl, D.INFRA, 110, 272, 0.975)
    hline(sl, 96, 850, 1824, INK, 1)
    for k, (big, what) in enumerate(s["proofs"]):
        x = 96 + k * 346
        if k:
            x += 18
        text(sl, x, 862, 326, 46, big, size=22, bold=True)
        text(sl, x, 918, 310, 62, what, size=11, color=INK2)


def s_load(prs, s, i):
    sl = frame(prs, s, i)
    data = [["Target users"] + s["tiers"]]
    for name, values in s["table"]:
        row = [name]
        for v in values:
            if v == "FAIL":
                row.append((v, {"bold": True, "color": WARN, "fill": WARN_SOFT}))
            elif v.startswith("pass"):
                row.append((v, {"bold": True, "color": ACCENT}))
            else:
                row.append((v, {"bold": False}))
        data.append(row)
    table(sl, 96, 258, data, [392] + [1336 // 7] * 7, 44, size=12, header_size=12,
          aligns=[PP_ALIGN.LEFT] + [PP_ALIGN.CENTER] * 7, name="Load results")
    text(sl, 96, 546, 960, 32, s["fixes_title"], size=13, bold=True)
    fixes_chart(sl, s["fixes"], 96, 580, 970, 352)
    picture(sl, s["shot"], 1124, 552, 700,
            "p95 latency by tier on 17 December, log scale: under 100 ms up to 10K, 2.5 s at 25K, 7 to 12 s from 50K")
    w = chip_width("measured")
    text(sl, 1124, 874, 700 - w - 8, 30, s["shot_caption"], size=11, color=INK3)
    chip(sl, 1824 - w, 871, "measured")
    text(sl, 96, 946, 1728, 30, s["footnote"], size=10.5, color=INK3)


def fixes_chart(slide, fixes, x, y, w, h):
    data = CategoryChartData()
    data.categories = [label for label, _, _ in fixes]
    data.add_series("before, % errors", [b for _, b, _ in fixes])
    data.add_series("after, % errors", [a for _, _, a in fixes])
    gf = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, px(x), px(y), px(w), px(h), data)
    gf.name = "Errors before and after fixes"
    chart = gf.chart
    chart.font.name, chart.font.size, chart.font.color.rgb = FONT, Pt(11), INK
    chart.has_title = False
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    cat = chart.category_axis
    cat.reverse_order = True
    cat.format.line.color.rgb = LINE
    val = chart.value_axis
    val.visible = False
    val.has_major_gridlines = False
    val.minimum_scale, val.maximum_scale = 0, 100
    plot = chart.plots[0]
    plot.gap_width, plot.overlap = 50, 0
    plot.has_data_labels = True
    labels = plot.data_labels
    labels.number_format, labels.number_format_is_linked = "0.00", False
    labels.position = XL_LABEL_POSITION.OUTSIDE_END
    labels.font.name, labels.font.size = FONT, Pt(10)
    for series, color in zip(plot.series, (WARN, ACCENT)):
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = color


BUILDERS = {
    "title": s_title, "problem": s_problem, "scoreboard": s_scoreboard, "architecture": s_architecture,
    "process": s_process, "orchestrator": s_orchestrator, "demo": s_demo, "infra": s_infra, "load": s_load,
}


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = px(1920), px(1080)
    prs.core_properties.title = f"{C.PRODUCT_NAME} - {C.DECK_TITLE}"
    prs.core_properties.author = "Project team"
    prs.core_properties.last_modified_by = "Project team"
    for i, s in enumerate(C.SLIDES):
        BUILDERS[s["layout"]](prs, s, i)
    # drop theme styles from shapes and connectors: they add shadows the design does not have
    for slide in prs.slides:
        for style in slide.shapes._spTree.findall(".//" + qn("p:style")):
            style.getparent().remove(style)
    out = HERE.parent / "final_presentation.pptx"
    prs.save(out)
    print(f"{out.name} written, {len(prs.slides)} slides")


if __name__ == "__main__":
    main()
