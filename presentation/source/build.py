"""Build index.html from deck_content.py + diagrams.py and check basic rules.

Run from the repository root: python presentation/source/build.py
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


def chip(status):
    return f'<span class="chip chip-{status}">{e(C.STATUS_LABEL[status])}</span>'


def fmt_time(sec):
    return f"{sec // 60}:{sec % 60:02d}"


def fmt_pct(v):
    return f"{v:.2f}"


# ---------- geometry ----------
def anchor(spec, nodes):
    if isinstance(spec, tuple):
        return spec
    nid, side = spec.split(".", 1)
    frac = 0.5
    if "@" in side:
        side, f = side.split("@")
        frac = float(f)
    x, y, w, h = nodes[nid][3:7]
    return {
        "r": (x + w, y + h * frac), "l": (x, y + h * frac),
        "t": (x + w * frac, y), "b": (x + w * frac, y + h),
    }[side]


def svg(spec, cls, label, extra=""):
    nodes = {n[0]: n for n in spec["nodes"]}
    mid = f"ah-{cls}"
    parts = [f'<svg class="diagram {cls}" viewBox="-6 -6 {spec["w"] + 12} {spec["h"] + 12}" role="img" aria-label="{e(label)}">',
             f'<defs><marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
             '<path d="M0,0 L10,5 L0,10 z" class="ah"/></marker></defs>']
    for gid, glabel, x, y, w, h in spec.get("groups", []):
        parts.append(f'<g class="group group-{gid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8"/>'
                     f'<text x="{x + 16}" y="{y + 30}">{e(glabel)}</text></g>')
    for i, (pts, kind, elabel, lxy) in enumerate(spec["edges"]):
        P = [anchor(p, nodes) for p in pts]
        d = "M" + " L".join(f"{x:g},{y:g}" for x, y in P)
        length = ' pathLength="1"' if kind in ("main", "gate", "back") else ""
        parts.append(f'<path class="edge edge-{kind}" d="{d}" marker-end="url(#{mid})" style="--d:{160 + i * 40}ms"{length}/>')
        if elabel:
            parts.append(f'<text class="e-label e-{kind}" x="{lxy[0]}" y="{lxy[1]}">{e(elabel)}</text>')
    for i, (nid, nlabel, sub, x, y, w, h, state) in enumerate(spec["nodes"]):
        parts.append(f'<g class="node node-{state}" style="--d:{i * 35}ms"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6"/>'
                     f'<text class="n-label" x="{x + w / 2:g}" y="{y + h / 2 - 6:g}">{e(nlabel)}</text>'
                     f'<text class="n-sub" x="{x + w / 2:g}" y="{y + h / 2 + 24:g}">{e(sub)}</text></g>')
    parts.append(extra + "</svg>")
    return "".join(parts)


# ---------- slide bodies ----------
def body_title(s):
    team = "".join(
        f'<li><span class="role">{e(t["role"])}</span><span class="person{"" if t["name"] else " pending"}">'
        f'{e(t["name"] or C.NAME_BLANK)}</span></li>' for t in C.TEAM)
    return f"""
    <div class="title-grid">
      <div class="title-copy">
        <p class="kicker">{e(C.COURSE)} · {e(C.DECK_TITLE)}</p>
        <h1 class="product" data-anim="lead">{e(C.PRODUCT_NAME)}</h1>
        <p class="lead" data-anim="support">{e(C.VALUE_PROP)}</p>
        <p class="track" data-anim="support">{e(C.TRACK)}</p>
        <ul class="team" data-anim="support">{team}</ul>
      </div>
      <figure class="shot title-shot" data-anim="support">
        <img src="{s['shot']}" alt="Demo listing card: monthly total 275 000 KZT plus unknown utilities, move-in cost 687 500 KZT">
        <figcaption>{e(s['shot_caption'])} {chip('demo')}</figcaption></figure>
    </div>"""


def body_problem(s):
    formula = "".join(
        f"<div class='eq'><p class='eq-name'>{e(a)}</p><p class='eq-sum'>{e(b)}</p><p class='eq-note'>{e(c)}</p></div>"
        for a, b, c in s["formula"])
    rows = "".join(f"<tr><th scope='row'>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in s["competitors"])
    h1, h2 = s["competitors_head"]
    return f"""
    <div class="eqs" data-anim="lead">{formula}</div>
    <div class="split-60" data-anim="support">
      <table class="plain"><thead><tr><th scope="col">{e(h1)}</th><th scope="col">{e(h2)}</th></tr></thead><tbody>{rows}</tbody></table>
      <aside class="panel"><h2 class="sub">{e(s['prompt_title'])}</h2><p>{e(s['prompt_text'])}</p></aside>
    </div>
    <p class="caption">{e(s['origin'])}</p>"""


def body_scoreboard(s):
    head = "".join(f"<th scope='col'>{e(h)}</th>" for h in s["head"])
    rows = "".join(
        f"<tr class='r-{st}'><th scope='row'>{e(a)}</th><td class='req'>{e(b)}</td><td class='ach'>{e(c)}</td><td>{chip(st)}</td></tr>"
        for a, b, c, st in s["rows"])
    side = "".join(f"<li>{e(x)}</li>" for x in s["side"])
    return f"""
    <div class="score-grid">
      <table class="score" data-anim="lead"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>
      <aside class="panel" data-anim="support"><h2 class="sub">{e(s['side_title'])}</h2><ul class="bullets">{side}</ul></aside>
    </div>"""


def body_architecture(s):
    return f"""
    <figure class="graph-wrap" data-anim="lead">
      {svg(D.APP, 'app', 'Application architecture: browser, ingress, web and API, PgBouncer, PostgreSQL, a worker, a resilient client to OpenStreetMap, Telegram and Google, and OpenTelemetry to Grafana. The OpenAPI contract generates the web client.')}
      <figcaption>{e(s['caption'])}</figcaption>
    </figure>"""


def body_process(s):
    steps = "".join(f"<li style='--i:{i}'><h3>{e(a)}</h3><p>{e(b)}</p></li>" for i, (a, b) in enumerate(s["steps"]))
    stats = "".join(f"<div class='count'><p class='big'>{e(a)}</p><p class='what'>{e(b)}</p></div>" for a, b in s["stats"])
    return f"""
    <ol class="steps" data-anim="lead">{steps}</ol>
    <div class="counts" data-anim="support">{stats}</div>
    <p class="skills-line" data-anim="support">{e(s['skills_line'])}</p>
    <p class="caption">{e(s['caption'])}</p>"""


def body_orchestrator(s):
    facts = "".join(
        f"<div class='fact'><h3>{e(a)} {chip(st)}</h3><p>{e(b)}</p></div>" for a, b, st in s["facts"])
    return f"""
    <figure class="graph-wrap" data-anim="lead">{svg(D.AGENT_GRAPH, 'agent', 'Orchestrator graph: intake, PM and spec, engineering review, dev agent, QA and security with retry back to dev or escalation, deploy to DEV and open a pull request, human approval gate, promotion to PROD.')}</figure>
    <div class="facts" data-anim="support">{facts}</div>"""


def body_demo(s):
    steps = "".join(
        f"<li style='--i:{i}'><span class='n'>{i + 1}</span><div><h3>{e(a)}</h3><p>{e(b)}</p></div></li>"
        for i, (a, b) in enumerate(s["steps"]))
    return f"""
    <ol class="demo-steps" data-anim="support">{steps}</ol>
    <figure class="shot demo-shot" data-anim="lead">
      <img src="{s['shot']}" alt="Three demo listings in Almaty sorted by monthly total: 249 000 KZT, 255 000 KZT, 275 000 KZT plus unknown utilities, each with its move-in cost">
      <figcaption>{chip('demo')} {e(s['shot_caption'])}</figcaption></figure>"""


def body_infra(s):
    nodes = {n[0]: n for n in D.INFRA["nodes"]}
    req = [anchor(p, nodes) for p in ("user.r", "ingress.l", "ingress.r", (478, 110), (478, 185), "api.l", "api.r", "pgb.l", "pgb.r", "pg.l")]
    d = "M" + " L".join(f"{x:g},{y:g}" for x, y in req)
    packet = f'<path id="req-path" class="req-path" d="{d}"/><circle class="packet" r="8"/>'
    proofs = "".join(f"<div class='proof'><p class='big'>{e(a)}</p><p>{e(b)}</p></div>" for a, b in s["proofs"])
    return f"""
    <figure class="graph-wrap" data-anim="lead">{svg(D.INFRA, 'infra', 'Infrastructure: a local kind cluster with ingress, web and API pods, PgBouncer, PostgreSQL, backups, telemetry, alerts, an on-call helper and a mock phone. Public VPS with SSL Labs grade A. EKS, managed database, WAF and secrets manager remain unverified.', packet)}</figure>
    <div class="proofs" data-anim="support">{proofs}</div>"""


def bars(fixes):
    top = max(b for _, b, _ in fixes)
    out = []
    for label, before, after in fixes:
        out.append(
            f"<div class='fix'><p class='fix-name'>{e(label)}</p>"
            f"<div class='bar'><span class='fill before' style='width:{before / top * 100:.1f}%'></span><span class='val'>before {fmt_pct(before)}</span></div>"
            f"<div class='bar'><span class='fill after' style='width:{max(after / top * 100, 0.4):.1f}%'></span><span class='val'>after {fmt_pct(after)}</span></div></div>")
    return "".join(out)


def body_load(s):
    head = "".join(f"<th scope='col'>{t}</th>" for t in s["tiers"])
    rows = ""
    for name, vals in s["table"]:
        cells = "".join(f"<td class='{'fail' if v == 'FAIL' else 'ok' if v.startswith('pass') else ''}'>{e(v)}</td>" for v in vals)
        rows += f"<tr><th scope='row'>{e(name)}</th>{cells}</tr>"
    return f"""
    <table class="tiers" data-anim="lead"><thead><tr><th scope="col">Target users</th>{head}</tr></thead><tbody>{rows}</tbody></table>
    <div class="load-low" data-anim="support">
      <div><h2 class="sub">{e(s['fixes_title'])}</h2><div class="fixes">{bars(s['fixes'])}</div></div>
      <figure class="shot"><img src="{s['shot']}" alt="p95 latency by tier on 17 December, log scale: under 100 ms up to 10K, 2.5 s at 25K, 7 to 12 s from 50K">
        <figcaption>{e(s['shot_caption'])} {chip('measured')}</figcaption></figure>
    </div>
    <p class="caption">{e(s['footnote'])}</p>"""


BODIES = {
    "title": body_title, "problem": body_problem, "scoreboard": body_scoreboard,
    "architecture": body_architecture, "process": body_process, "orchestrator": body_orchestrator,
    "demo": body_demo, "infra": body_infra, "load": body_load,
}


def slide_html(i, s):
    n = len(C.SLIDES)
    head = ""
    if s["layout"] != "title":
        status = chip(s["lead_status"]) + " " if s.get("lead_status") else ""
        head = (f'<h1 class="headline" data-anim="lead">{e(s["title"])}</h1>'
                f'<p class="lead" data-anim="support">{status}{e(s["lead"])}</p>')
    return f"""
<section class="slide layout-{s['layout']}" id="{s['id']}" data-section="{s['section']}" data-seconds="{s['seconds']}"
  aria-label="Slide {i + 1} of {n}: {e(s['title'] or C.PRODUCT_NAME)}">
  <header class="meta"><span class="sec">{e(C.SECTIONS[s['section']])}</span><span class="time">{fmt_time(s['seconds'])}</span></header>
  <div class="content">{head}<div class="body">{BODIES[s['layout']](s)}</div></div>
  <footer class="foot"><span>{e(C.PRODUCT_NAME)} · {e(C.COURSE)}</span><span class="num">{i + 1} / {n}</span></footer>
  <aside class="notes" hidden>{e(s['notes'])}</aside>
</section>"""


def build_html():
    slides = "".join(slide_html(i, s) for i, s in enumerate(C.SLIDES))
    sections = "".join(f'<li data-section="{k}">{e(v)}</li>' for k, v in C.SECTIONS.items())
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(C.PRODUCT_NAME)} · {e(C.DECK_TITLE)}</title>
<link rel="stylesheet" href="styles.css">
</head>
<body>
<a class="skip" href="#s1">Skip to slides</a>
<main class="deck">{slides}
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
    (OUT / "index.html").write_text(html, encoding="utf-8", newline="\n")
    return html


def lint(html):
    """Fail the build on dashes, on an over-long plan and on missing images."""
    text = re.sub(r"<[^>]+>", " ", html)
    bad = [ch for ch in ("—", "–") if ch in text]
    if bad:
        raise SystemExit(f"build: banned dash characters found: {bad}")
    if C.TOTAL_SECONDS > 420:
        raise SystemExit(f"build: plan is {C.TOTAL_SECONDS}s, over the 7-minute limit")
    for src in re.findall(r'<img src="([^"]+)"', html):
        if not (OUT / src).is_file():
            raise SystemExit(f"build: missing image {src}")


if __name__ == "__main__":
    h = build_html()
    lint(h)
    print(f"index.html written, {len(C.SLIDES)} slides, planned {fmt_time(C.TOTAL_SECONDS)}")
