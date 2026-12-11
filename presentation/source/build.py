"""Build index.html (and content checks) from deck_content.py + diagrams.py.

Run: python presentation/source/build.py
Outputs: presentation/index.html
"""
from html import escape as e
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
sys.path.insert(0, str(HERE))
import deck_content as C  # noqa: E402
import diagrams as D  # noqa: E402

STATUS_LABEL = {
    "measured": "Measured", "calculated": "Calculated", "planned": "Planned",
    "missing": "Missing evidence", "required": "Course target",
}


def chip(status):
    return f'<span class="chip chip-{status}">{STATUS_LABEL[status]}</span>'


def fmt_time(sec):
    return f"{sec // 60}:{sec % 60:02d}"


# ---------- geometry ----------
def anchor(spec, nodes):
    if isinstance(spec, tuple):
        return spec
    nid, side = spec.split(".", 1)
    frac = 0.5
    if "@" in side:
        side, f = side.split("@")
        frac = float(f)
    _, _, _, x, y, w, h = nodes[nid]
    return {
        "r": (x + w, y + h * frac), "l": (x, y + h * frac),
        "t": (x + w * frac, y), "b": (x + w * frac, y + h),
    }[side]


def path_d(points, nodes):
    pts = [anchor(p, nodes) for p in points]
    return "M" + " L".join(f"{x:g},{y:g}" for x, y in pts), pts


def node_svg(n, cls="node", delay=0):
    nid, label, sub, x, y, w, h = n
    return (
        f'<g class="{cls}" data-id="{nid}" style="--d:{delay}ms">'
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>'
        f'<text class="n-label" x="{x + w / 2:g}" y="{y + h / 2 - 4:g}">{e(label)}</text>'
        f'<text class="n-sub" x="{x + w / 2:g}" y="{y + h / 2 + 22:g}">{e(sub)}</text></g>'
    )


def agent_graph_svg():
    g = D.AGENT_GRAPH
    nodes = {n[0]: n for n in g["nodes"]}
    order = ["intake", "pm", "eng", "dev", "qa", "deploy", "prod", "ask", "esc"]
    parts = [f'<svg class="diagram agent-graph" viewBox="-10 0 {g["w"] + 20} {g["h"]}" role="img" '
             f'aria-label="Reference agent graph from the course brief: intake, PM and spec, engineering review, '
             f'dev agent, QA and security with retry back to dev or escalation, deploy to DEV, human gate, production.">',
             '<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             '<path d="M0,0 L10,5 L0,10 z" class="ah"/></marker></defs>']
    for i, (pts, label, lxy, kind) in enumerate(g["edges"]):
        d, _ = path_d(pts, nodes)
        pl = '' if kind == "branch" else ' pathLength="1"'
        parts.append(f'<path class="edge edge-{kind}" d="{d}" marker-end="url(#ah)" style="--d:{180 + i * 45}ms"{pl}/>')
        if label:
            parts.append(f'<text class="e-label e-{kind}" x="{lxy[0]}" y="{lxy[1]}" style="--d:{260 + i * 45}ms">{e(label)}</text>')
    for i, nid in enumerate(order):
        parts.append(node_svg(nodes[nid], f"node node-required{' node-side' if nid in ('ask', 'esc') else ''}", i * 55))
    parts.append("</svg>")
    return "".join(parts)


def infra_svg():
    g = D.INFRA
    nodes = {n[0]: n for n in g["nodes"]}
    parts = [f'<svg class="diagram infra" viewBox="-10 -10 {g["w"] + 20} {g["h"] + 10}" role="img" '
             'aria-label="Required production infrastructure from the course brief. None of it is verified yet.">',
             '<defs><marker id="ah2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             '<path d="M0,0 L10,5 L0,10 z" class="ah"/></marker></defs>']
    for gid, label, x, y, w, h in g["groups"]:
        parts.append(f'<g class="group group-{gid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>' +
                     (f'<text x="{x + 14}" y="{y + 28}">{e(label)}</text></g>' if gid in ("cluster", "ns_dev") else
                      f'<text x="{x + w - 14}" y="{y + h - 12}" text-anchor="end">{e(label)}</text></g>'))
    req_pts = []
    for pts, kind in g["edges"]:
        d, p = path_d(pts, nodes)
        parts.append(f'<path class="edge edge-{kind}" d="{d}" marker-end="url(#ah2)"/>')
        if kind == "req":
            req_pts.append(p)
    for i, n in enumerate(g["nodes"]):
        parts.append(node_svg(n, "node node-required", i * 30))
    # animated request packet along the request path (explanation motion, see presentation.js)
    flat = []
    for p in req_pts:
        flat.extend(p)
    d = "M" + " L".join(f"{x:g},{y:g}" for x, y in flat)
    parts.append(f'<path id="req-path" class="req-path" d="{d}"/><circle class="packet" r="7"/>')
    parts.append("</svg>")
    return "".join(parts)


# ---------- slide bodies ----------
def body_title(s):
    name = C.PRODUCT_NAME or "Product name pending"
    vp = C.VALUE_PROP or "One-line value proposition will come from the PRD."
    team = "".join(
        f'<li><span class="role">{e(t["role"])}</span><span class="person{"" if t["name"] else " pending"}">'
        f'{e(t["name"] or "Name pending")}</span></li>' for t in C.TEAM)
    return f"""
    <div class="title-grid">
      <div class="title-copy">
        <p class="kicker">{e(C.COURSE)} · {e(C.DECK_TITLE)}</p>
        <h1 class="product" data-anim="lead">{e(name)}</h1>
        <p class="lead" data-anim="support">{e(vp)}</p>
        <ul class="team" data-anim="support">{team}</ul>
      </div>
      <figure class="slot" data-anim="support"><span>{e(s['visual_slot'])}</span>{chip('missing')}</figure>
    </div>"""


def checklist(items):
    """One status chip per list when every item shares it, per-row chips otherwise."""
    same = len({st for _, st in items}) == 1
    rows = "".join(f"<li><span>{e(t)}</span>{'' if same else chip(st)}</li>" for t, st in items)
    return "<ul class='checklist" + (" uniform" if same else "") + "'>" + rows + "</ul>"


def checklist_status(items):
    sts = {st for _, st in items}
    return f"All {len(items)}: {chip(sts.pop())}" if len(sts) == 1 else ""


def body_problem(s):
    tracks = "".join(f"<div class='track'><h3>{e(a)}</h3><p>{e(b)}</p></div>" for a, b in s["tracks"])
    return f"""
    <div class="split-60">
      <div data-anim="lead"><h2 class="sub">What this slide must prove <span class="sub-status">{checklist_status(s['checklist'])}</span></h2>{checklist(s['checklist'])}</div>
      <aside class="tracks" data-anim="support"><h2 class="sub">Course tracks {chip('required')}</h2>{tracks}</aside>
    </div>"""


def body_scoreboard(s):
    rows = "".join(
        f"<tr><th scope='row'>{e(label)}<small>{e(src)}</small></th><td class='req'>{e(req)}</td>"
        f"<td class='ach'>{e(ach) if ach else chip('missing')}</td></tr>" for label, req, ach, src in s["rows"])
    return f"""
    <table class="score" data-anim="lead">
      <thead><tr><th scope="col">Evidence</th><th scope="col">Required</th><th scope="col">Achieved</th></tr></thead>
      <tbody>{rows}</tbody>
    </table>"""


def body_architecture(s):
    return f"""
    <div class="split-60">
      <figure class="slot tall" data-anim="lead"><span>{e(s['visual_slot'])}</span>{chip('missing')}</figure>
      <div data-anim="support"><h2 class="sub">Components to verify <span class="sub-status">{checklist_status(s['checklist'])}</span></h2>{checklist(s['checklist'])}</div>
    </div>"""


def body_pipeline(s):
    pillars = "".join(f"<div class='pillar'><h3>{e(a)}</h3><p>{e(b)}</p></div>" for a, b in s["pillars"])
    return f"""
    <div class="pillars" data-anim="support">{pillars}</div>
    <figure class="graph-wrap" data-anim="lead">
      {agent_graph_svg()}
      <figcaption>Reference graph, final-project-requirements.md section 2.3 {chip('required')} Implemented graph {chip('missing')}</figcaption>
    </figure>"""


def body_skills(s):
    counts = "".join(
        f"<div class='count'><p class='big'>{e(req)}</p><p class='what'>{e(label)}</p>"
        f"<p class='got'>Achieved: {e(ach) if ach else chip('missing')}</p></div>" for label, req, ach in s["counts"])
    flow = "".join(f"<li style='--i:{i}'>{e(step)}</li>" for i, step in enumerate(s["phone_flow"]))
    return f"""
    <div class="counts" data-anim="lead">{counts}</div>
    <div class="flow-wrap" data-anim="support"><h2 class="sub">Required phone-to-DEV path {chip('required')}</h2><ol class="flow">{flow}</ol>
    <p class="note">Proof needed: phone-triggered Issue, full run log, merged PR, DEV URL, phone screenshots. {chip('missing')}</p></div>"""


def body_demo(s):
    rows = "".join(f"<div class='drow'><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in s["demo_rows"])
    return f"""
    <div class="split-60">
      <figure class="slot tall" data-anim="lead"><span>Live demo window, backup recording on standby</span>{chip('missing')}</figure>
      <dl class="demo" data-anim="support">{rows}</dl>
    </div>"""


def body_infra(s):
    return f"""
    <figure class="graph-wrap infra-wrap" data-anim="lead">{infra_svg()}
      <figcaption>Every box is a course target {chip('required')} Proof for each box {chip('missing')}</figcaption></figure>"""


def body_load(s):
    head = "".join(f"<th scope='col'>{t}</th>" for t in s["tiers"])
    rows = "".join(
        f"<tr><th scope='row'>{e(m)}</th>" + "".join("<td class='untested'>untested</td>" for _ in s["tiers"]) + "</tr>"
        for m in s["metrics"])
    return f"""
    <div class="load-grid">
      <div data-anim="lead"><p class="tier-status">Results for all tiers: {chip('missing')}</p><table class="tiers"><thead><tr><th scope="col">Target users</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>
      <aside class="side" data-anim="support">
        <div class="law"><h2 class="sub">Little's Law</h2><p class="formula">L = λ × W</p>
        <p>Concurrent users = arrival rate × average session time. Values come from the test plan, not from this slide.</p></div>
        <div class="bneck"><h2 class="sub">Main bottleneck</h2><p>Before, fix, after: {chip('missing')}</p></div>
      </aside>
    </div>"""


BODIES = {
    "title": body_title, "problem": body_problem, "scoreboard": body_scoreboard,
    "architecture": body_architecture, "pipeline": body_pipeline, "skills": body_skills,
    "demo": body_demo, "infra": body_infra, "load": body_load,
}


def slide_html(i, s):
    n = len(C.SLIDES)
    head = ""
    if s["layout"] != "title":
        head = (f'<h1 class="headline" data-anim="lead">{e(s["title"])}</h1>'
                f'<p class="lead" data-anim="support">{e(s["lead"])}</p>')
    return f"""
<section class="slide layout-{s['layout']}" id="{s['id']}" data-section="{s['section']}" data-seconds="{s['seconds']}"
  aria-label="Slide {i + 1} of {n}: {e(s['title'] or C.PRODUCT_NAME or 'Title')}">
  <header class="meta"><span class="sec">{e(C.SECTIONS[s['section']])}</span><span class="time">{fmt_time(s['seconds'])}</span></header>
  <div class="content">{head}<div class="body">{BODIES[s['layout']](s)}</div></div>
  <footer class="foot"><span>{e(C.PRODUCT_NAME or C.COURSE)}</span><span class="num">{i + 1} / {n}</span></footer>
  <aside class="notes" hidden>{e(s['notes'])}</aside>
</section>"""


def build_html():
    slides = "".join(slide_html(i, s) for i, s in enumerate(C.SLIDES))
    sections = "".join(
        f'<li data-section="{k}">{e(v)}</li>' for k, v in C.SECTIONS.items())
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(C.PRODUCT_NAME or C.COURSE)} · {e(C.DECK_TITLE)}</title>
<link rel="stylesheet" href="styles.css">
</head>
<body>
<a class="skip" href="#s1">Skip to slides</a>
<main class="deck" aria-live="polite">{slides}
</main>
<nav class="hud" aria-label="Presentation controls">
  <button type="button" class="prev" aria-label="Previous slide">Prev</button>
  <ol class="sections">{sections}</ol>
  <span class="counter" aria-live="polite">1 / {len(C.SLIDES)}</span>
  <span class="clock" title="Planned time used so far">0:00 / {fmt_time(C.TOTAL_SECONDS)}</span>
  <button type="button" class="next" aria-label="Next slide">Next</button>
  <div class="progress"><span></span></div>
</nav>
<script src="presentation.js"></script>
</body>
</html>
"""
    (OUT / "index.html").write_text(html, encoding="utf-8")
    return html


def lint(html):
    """Fail the build on banned characters from the design-taste-frontend skill."""
    text = re.sub(r"<[^>]+>", " ", html)
    bad = [ch for ch in ("—", "–") if ch in text]
    if bad:
        raise SystemExit(f"build: banned dash characters found: {bad}")
    if C.TOTAL_SECONDS > 420:
        raise SystemExit(f"build: plan is {C.TOTAL_SECONDS}s, over the 7-minute limit")


if __name__ == "__main__":
    h = build_html()
    lint(h)
    print(f"index.html written, {len(C.SLIDES)} slides, planned {fmt_time(C.TOTAL_SECONDS)}")
