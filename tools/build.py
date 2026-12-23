#!/usr/bin/env python3
"""Rebuild a week's boards: the section index and one page per section.

    python3 tools/build.py wk12

Reads <week>/sections.json (sections + class times) and <week>/data/<code>.json
(posts, made by tools/extract.py). A section with no data file shows on the
index as "coming soon". Photos: <week>/img/<code>-<n>.jpg, thumbnails in thumbs/.

Every page fits one screen, except the index once every section has a board:
it then scrolls, one band of company tiles per section. A section page opens as a grid of company tiles
(photo + the start of the profile); tapping one presents that company (#p<n>):
photo on the left, the whole profile on the right, ◀ ▶ / arrow keys / a
clicker to move between companies.
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ACCENT = {"CA48": "#db2777", "EC30": "#0d9488", "BS11": "#c2410c",
          "TS66": "#7c3aed", "CA50": "#2563eb", "AC21": "#15803d",
          "TS57": "#2563eb", "BS15": "#db2777", "TS61": "#0d9488"}  # GE5071 (BS11 is in both courses)
TINTS = ["#ffd9e2", "#fff0b3", "#cdf3e4", "#d4e8ff", "#e6dcff", "#ffe0c7"]

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Fredoka:wght@500;600;700&'
         'family=Nunito:wght@500;700;800&family=Sarabun:wght@400;600;700&display=swap" rel="stylesheet">')

BASE_CSS = """
:root{--ink:#1d1a3a;--muted:#5f5b80;--paper:#fffaf2;--acc:#6d4aff}
*{box-sizing:border-box}
html,body{margin:0}
body{background:var(--paper) radial-gradient(#e8dfcf 1.2px,transparent 1.4px) 0 0/18px 18px;color:var(--ink);
  font-family:'Nunito','Sarabun',system-ui,-apple-system,'Segoe UI',sans-serif}
.dsp{font-family:'Fredoka','Sarabun',system-ui,sans-serif}
header.top{position:relative;overflow:hidden;background:var(--acc);color:#fff;padding:12px 18px 14px;flex:none;border-bottom:3px solid var(--ink)}
header.top::before{content:"";position:absolute;right:-40px;top:-60px;width:180px;height:180px;border-radius:50%;background:rgba(255,255,255,.14)}
header.top::after{content:"";position:absolute;right:120px;bottom:-46px;width:84px;height:84px;border-radius:50%;background:#ffd34d;border:3px solid var(--ink)}
header.top .row{position:relative;z-index:1;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.pill{display:inline-block;background:#fff;color:var(--ink);border:2px solid var(--ink);border-radius:999px;padding:1px 10px;font-weight:800;font-size:12px;letter-spacing:.04em;text-transform:uppercase;text-decoration:none}
a.pill:hover{background:#ffd34d}
header.top h1{position:relative;z-index:1;margin:6px 0 2px;font-size:clamp(20px,3.2vw,30px);line-height:1.2;font-weight:600}
header.top p{position:relative;z-index:1;margin:0;font-size:13px;font-weight:700;opacity:.92;max-width:62ch}
.sticker{display:inline-block;background:#fff;color:var(--ink);border:2px solid var(--ink);border-radius:10px;padding:0 9px;
  box-shadow:3px 3px 0 var(--ink);transform:rotate(-3deg);font-weight:700}
.card{background:#fff;border:2px solid var(--ink);border-radius:16px;box-shadow:4px 4px 0 var(--ink)}
a.card,a.co{text-decoration:none;color:inherit;transition:transform .12s,box-shadow .12s}
a.card:hover,a.card:focus-visible,a.co:hover,a.co:focus-visible{transform:translate(-2px,-2px);box-shadow:6px 6px 0 var(--ink);outline:none}
footer{flex:none;text-align:center;color:var(--muted);font-size:12px;font-weight:700;padding:4px 16px 8px}
@media (max-width:560px){header.top::after{display:none}header.top{padding:10px 14px 12px}}
"""


# ---------- Week 14 · Describe a Chart, company version (11 Nov 2026) ----------
# Ladpet gave each pair one company and its six charts (one per aspect); the posts keep "co" (the company's
# index) and "aspects" (one sentence per chart). Data + logos are copied from the Ladpet app:
# tools/wk14_companies.json (= Teaching/_slide_toolkit/wk14_companies.json) and assets/wk14/.
_COMPANIES = None


def companies():
    global _COMPANIES
    if _COMPANIES is None:
        _COMPANIES = json.loads((ROOT / "tools" / "wk14_companies.json").read_text(encoding="utf-8"))
    return _COMPANIES


def company_of(p):
    co = p.get("co")
    cs = companies()["companies"]
    return cs[co] if isinstance(co, int) and 0 <= co < len(cs) else None


def logo_src(c):
    return "../assets/wk14/" + c["logo"].rsplit("/", 1)[-1]


def chart_svg(chart, accent="#d9480f"):
    """One line chart as SVG — a port of the Ladpet app's chartSvg (compact)."""
    W, H = 360, 190
    fmt = (lambda v: f"{v:,}") if chart.get("comma") else (lambda v: str(v))
    steps = list(range(chart["lo"], chart["hi"] + 1, chart["step"]))
    left = 14 + max(len(fmt(v)) for v in steps) * 7.2
    right, top, bottom = W - 12, 26, H - 26
    n = len(chart["values"])
    x = lambda i: left + (i + 0.5) * (right - left) / n
    y = lambda v: bottom - (v - chart["lo"]) / (chart["hi"] - chart["lo"]) * (bottom - top)
    font = 'font-family="Nunito,system-ui,sans-serif"'
    out = []
    for v in steps:
        out.append(f'<line x1="{left:.1f}" x2="{right}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#e5e7eb" stroke-width="1"/>')
        out.append(f'<text x="{left - 6:.1f}" y="{y(v) + 4:.1f}" text-anchor="end" font-size="11" fill="#64748b" {font}>{fmt(v)}</text>')
    for i, lab in enumerate(chart["labels"]):
        out.append(f'<text x="{x(i):.1f}" y="{H - 8}" text-anchor="middle" font-size="11" font-weight="700" fill="#334155" {font}>{esc(lab)}</text>')
    vals = chart["values"]
    pts = [(x(i), y(v)) for i, v in enumerate(vals)]
    out.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="none" stroke="{accent}" stroke-width="3" stroke-linejoin="round"/>')
    for i, (px, py) in enumerate(pts):
        v = vals[i]
        nb = [vals[j] for j in (i - 1, i + 1) if 0 <= j < n]
        below = any(u - v > 0.08 * (chart["hi"] - chart["lo"]) for u in nb) and bottom - py > 22
        out.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.5" fill="{accent}"/>')
        out.append(f'<text x="{px:.1f}" y="{py + 17 if below else py - 9:.1f}" text-anchor="middle" font-size="11" font-weight="800" fill="#0b3b3c" {font}>{fmt(v)}</text>')
    return f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{esc(chart["title"])}">{"".join(out)}</svg>'


def shown_aspects(p):
    """Indexes of the aspects a post's charts show: its "pick" (two-chart version) or all six."""
    return p.get("pick") or list(range(len(companies()["aspects"])))


def company_slide_body(p, c):
    """The pair's charts (six, or the company's two picked ones), each with its sentence under it."""
    aspects = companies()["aspects"]
    cells = []
    for k, i in enumerate(shown_aspects(p)):
        a = aspects[i]
        ch = c["charts"][i] if c else None
        sent = (p.get("aspects") or [])[k] if k < len(p.get("aspects") or []) else ""
        cells.append(f'<div class="cc"><div class="ct"><b>{k + 1} · {esc(a)}</b>{" " + esc(ch["title"]) if ch else ""}</div>'
                     f'{chart_svg(ch) if ch else ""}<p>{esc(sent) if sent else "—"}</p></div>')
    return f'<div class="cg{" two" if len(cells) == 2 else ""}">{"".join(cells)}</div>'


def esc(s):
    return html.escape(s, quote=True)


# ---------- profile text → headed sections ----------

NUM = re.compile(r"^\s*(\d{1,2})\s*\.\s*(?!\d)(.*)$")
BULLET = re.compile(r"^[*•\-–]\s+(.*)$")
PIPE_RULE = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?$")


def table_cells(line):
    """A table row pasted from Word / Sheets (tab-separated) or written in Markdown (| a | b |): its cells, else None."""
    if "\t" in line:
        cells = [c.strip() for c in line.split("\t")]
    elif line.count("|") >= 2:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
    else:
        return None
    cells = [c for c in cells if c]
    return cells if len(cells) >= 2 else None


COLON = re.compile(r"^([^\d*•\-–:][^:]{0,38}?)\s*:\s*(.+)$")
KNOWN = re.compile(r"^(products?\s*(?:&|and|/)\s*services?|history\s*(?:&|and)\s*milestones?|goals?|"
                   r"customers?\s*(?:&|and)\s*markets?|what makes \S+(?: it)? different|numbers that changed|"
                   r"key figures[^()]{0,30})(\s*\([^)]*\)?)?", re.I)
HEADWORD = re.compile(r"products?|services?|history|milestone|goals?|customers?|markets?|different|numbers|figures|"
                      r"sales|strengths?|company|business|conclusion|summary|ผลิตภัณฑ์|ประวัติ|เป้าหมาย|ลูกค้า|"
                      r"แตกต่าง|จุดเด่น|ตัวเลข|สรุป", re.I)
ICONS = [(r"number|figure|sales|metric|ตัวเลข|ยอดขาย", "📈"), (r"goal|เป้าหมาย", "🎯"),
         (r"customer|market|ลูกค้า|ตลาด", "👥"), (r"different|strength|achieve|แตกต่าง|จุดเด่น|จุดต่าง", "✨"),
         (r"product|service|ผลิตภัณฑ์|บริการ", "🛍️"), (r"history|milestone|founded|ประวัติ|ก่อตั้ง", "📜"),
         (r"company|business", "🏢"), (r"conclusion|summary|สรุป", "💬")]


def norm(s):
    s = re.sub(r"company\s*(name|profile)", "", s.lower())
    return re.sub(r"[\W_]+", "", s)


def icon(h):
    for pat, ic in ICONS:
        if re.search(pat, h, re.I):
            return ic
    return ""


def tidy_heading(h):
    h = h.strip().strip(":").strip()
    if h and h == h.lower() and re.search(r"[a-z]", h):
        h = re.sub(r"\b([a-z])", lambda m: m.group(1).upper(), h)
    return h


def split_numbered(rest):
    c = re.match(r"^([^:]{2,60}?)\s*:\s*(.*)$", rest)
    if c and re.search(r"[A-Za-z฀-๿]", c.group(1)):
        return c.group(1), c.group(2)
    if len(rest) <= 60:
        return rest, ""
    k = KNOWN.match(rest)
    if k:
        return k.group(0), rest[k.end():]
    return "", rest


def parse(text, company):
    lines = [l.strip() for l in text.replace("\r", "").split("\n")]
    lines = [l.replace("\\.", ".") for l in lines if l]
    tagline = None
    if lines and not NUM.match(lines[0]):
        nf, nc = norm(lines[0]), norm(company)
        if nf and (nf in nc or (nc in nf and len(nf) <= len(nc) + 3)):
            lines = lines[1:]
        elif nc and nc in nf and len(lines[0]) <= 80:
            tagline, lines = lines[0], lines[1:]
    numbered = any(NUM.match(l) for l in lines)
    secs, cur = [], None
    for l in lines:
        if PIPE_RULE.match(l):  # the |---|---| line under a Markdown table header
            continue
        cells = table_cells(l)
        if cells:
            if cur is None:
                cur = {"h": "", "items": []}
                secs.append(cur)
            if cur["items"] and cur["items"][-1][0] == "tbl":
                cur["items"][-1][1].append(cells)
            else:
                cur["items"].append(("tbl", [cells]))
            continue
        m = NUM.match(l)
        if m:
            h, body = split_numbered(m.group(2).strip())
            cur = {"h": tidy_heading(h), "items": [("t", body.strip())] if body.strip() else []}
            secs.append(cur)
            continue
        b = BULLET.match(l)
        c = None if b else COLON.match(l)
        if c and re.search(r"[A-Za-z฀-๿]", c.group(1)):
            if numbered and cur is not None:
                cur["items"].append(("kv", c.group(1).strip(), c.group(2).strip()))
            else:
                cur = {"h": tidy_heading(c.group(1)), "items": [("t", c.group(2).strip())]}
                secs.append(cur)
            continue
        # in a numbered profile the numbers mark the headings; otherwise guess from short topic lines
        if not b and (re.fullmatch(r"(conclusion|summary|สรุป)\W*", l, re.I) if numbered else
                      len(l) <= 45 and not l.endswith(".") and HEADWORD.search(l) and (cur is None or cur["items"])):
            cur = {"h": tidy_heading(l), "items": []}
            secs.append(cur)
            continue
        if cur is None:
            cur = {"h": "", "items": []}
            secs.append(cur)
        cur["items"].append(("b", b.group(1)) if b else ("t", l))
    return tagline, secs


def short_heading(h):
    s = re.sub(r"\s*\([^)]*[฀-๿][^)]*\)?\s*$", "", h).strip()
    return s or h


def excerpt_html(tagline, secs):
    out = [f'<p class="tg">{esc(tagline)}</p>'] if tagline else []
    for s in secs:
        parts = [f"{esc(i[1])}: {esc(i[2])}" if i[0] == "kv" else
                 "📊 " + " · ".join(esc(r[0]) for r in i[1][1:]) if i[0] == "tbl" else esc(i[1]) for i in s["items"]]
        head = f'<b>{icon(s["h"])} {esc(short_heading(s["h"]))}</b> ' if s["h"] else ""
        out.append(f"<p>{head}{' · '.join(parts)}</p>")
    return "".join(out)


def table_html(rows):
    """First row = header; cells that are numbers line up on the right."""
    n = max(len(r) for r in rows)
    num = re.compile(r"^[\d.,%+\-–\s]+(?:baht|THB|฿|k|K|M)?$")
    out = ['<div class="tbl"><table>']
    for k, r in enumerate(rows):
        tag = "th" if k == 0 and len(rows) > 1 else "td"
        r = r + [""] * (n - len(r))
        out.append("<tr>" + "".join(f'<{tag}{" class=n" if j and num.match(c) else ""}>{esc(c)}</{tag}>'
                                    for j, c in enumerate(r)) + "</tr>")
    out.append("</table></div>")
    return "".join(out)


def full_html(tagline, secs):
    out = [f'<p class="tg">{esc(tagline)}</p>'] if tagline else []
    for s in secs:
        out.append('<div class="sec">')
        if s["h"]:
            out.append(f'<h3><span class="ic">{icon(s["h"]) or "•"}</span>{esc(s["h"])}</h3>')
        ul = []
        for i in s["items"]:
            if i[0] == "b":
                ul.append(f"<li>{esc(i[1])}</li>")
                continue
            if ul:
                out.append("<ul>" + "".join(ul) + "</ul>")
                ul = []
            if i[0] == "tbl":
                out.append(table_html(i[1]))
                continue
            out.append(f"<p><b>{esc(i[1])}:</b> {esc(i[2])}</p>" if i[0] == "kv" else f"<p>{esc(i[1])}</p>")
        if ul:
            out.append("<ul>" + "".join(ul) + "</ul>")
        out.append("</div>")
    return "".join(out)


# ---------- section page ----------

SECTION_CSS = """
html,body{height:100%;overflow:hidden}
body{display:flex;flex-direction:column;height:100dvh}
html.full header.top,html.tiles .bar,html.tiles #slides,html.full #tiles{display:none}
#tiles{flex:1;min-height:0;display:flex;flex-direction:column;gap:10px;padding:14px 18px 16px;width:100%;max-width:1840px;margin:0 auto}
.hint{flex:none;font-weight:800;font-size:13px;color:var(--muted)}
.hint b{color:var(--acc)}
.grid{flex:1;min-height:0;display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(260px,1fr))}
.co{display:flex;min-width:0;min-height:0;overflow:hidden;background:#fff;border:2px solid var(--ink);border-radius:16px;box-shadow:4px 4px 0 var(--ink)}
.grid.v .co{flex-direction:column}
.co .ph{flex:none;position:relative;background:var(--tint);width:var(--pw,40%)}
.grid.v .co .ph{width:auto;height:var(--phh,45%);border-bottom:2px solid var(--ink)}
.grid.h .co .ph{border-right:2px solid var(--ink)}
.co .ph img{position:absolute;inset:6px;width:calc(100% - 12px);height:calc(100% - 12px);object-fit:contain;border-radius:8px}
.co.pic .ph{flex:1;width:auto;height:auto}
.co .tx{flex:1;min-width:0;min-height:0;display:flex;flex-direction:column;padding:8px 11px 7px;font-size:var(--fs,12px)}
.co.pic .tx{flex:none}
.grid.h .co.pic .tx{width:42%}
.co .nm{flex:none;font-family:'Fredoka','Sarabun',sans-serif;font-weight:600;font-size:1.32em;line-height:1.15;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.co .by{flex:none;margin:3px 0 4px;font-size:.88em;font-weight:800;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.co .by span,.slide .by span{background:var(--tint);border:1.5px solid var(--ink);border-radius:999px;padding:0 .5em;color:var(--ink)}
.co .det{flex:1;min-height:0;overflow:hidden;line-height:1.38;-webkit-mask-image:linear-gradient(#000 62%,transparent);mask-image:linear-gradient(#000 62%,transparent)}
.co .det p{margin:0 0 3px}
.co .det b{color:var(--acc);font-weight:800}
.co .det .tg,.slide .tg{font-style:italic;font-weight:700}
.co .more{flex:none;align-self:flex-end;font-weight:800;font-size:.92em;color:var(--acc)}
.grid.tight .co .more,.grid.tight .co .det b{display:none}
.grid.tight .co .by{margin:2px 0 3px}
.co.pic .det{flex:none;color:var(--muted);font-weight:700;-webkit-mask-image:none;mask-image:none}
@media (max-width:560px){#tiles{padding:10px 12px 12px;gap:8px}.grid{gap:10px}}

.bar{flex:none;display:flex;align-items:center;gap:10px;padding:8px 14px;background:var(--acc);color:#fff;border-bottom:3px solid var(--ink)}
.bar .ttl{font-weight:600;font-size:17px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;min-width:0}
.bar .ttl .sticker{font-size:15px;margin-right:6px}
.bar .sp{flex:1}
.bar button,.bar a.pill{font:inherit;cursor:pointer}
.bar button{background:#fff;color:var(--ink);border:2px solid var(--ink);border-radius:999px;font-weight:800;font-size:14px;padding:2px 12px;line-height:1.4}
.bar button:hover{background:#ffd34d}
.bar button:disabled{opacity:.4;cursor:default;background:#fff}
.bar .count{font-weight:800;font-size:14px;min-width:3.6em;text-align:center}
#slides{flex:1;min-height:0;padding:16px 20px 20px;width:100%;max-width:1840px;margin:0 auto}
.slide{display:none;height:100%;gap:22px;grid-template-columns:minmax(0,1fr) minmax(0,1.12fr);grid-template-rows:minmax(0,1fr)}
.slide.on{display:grid;animation:slidein .35s ease-out}
.slide.nopic{grid-template-columns:minmax(0,1fr)}
.slide.pic{grid-template-columns:minmax(0,1.7fr) minmax(0,1fr)}
@keyframes slidein{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
.slide .photo{position:relative;background:var(--tint);overflow:hidden;min-height:0}
.slide .photo img{position:absolute;inset:16px;width:calc(100% - 32px);height:calc(100% - 32px);object-fit:contain;border-radius:12px}
.slide .txt{min-height:0;overflow:hidden;padding:1.1em 1.4em;font-size:var(--f,18px);line-height:1.45}
.slide.scroll .txt{overflow:auto}
.slide h2{margin:0;font-size:2em;font-weight:600;line-height:1.1}
.slide .by{margin:.35em 0 .5em;font-weight:800;font-size:.85em;color:var(--muted)}
.slide h3{margin:.7em 0 .1em;font-size:1em;font-weight:800;color:var(--acc);display:flex;gap:.35em;align-items:baseline}
.slide p{margin:.12em 0}.slide ul{margin:.12em 0;padding-left:1.3em}
.slide .body.c2{columns:2;column-gap:1.8em}
.slide .body.c2 .sec{break-inside:avoid}
.slide .tbl{margin:.35em 0 .2em;break-inside:avoid}
.slide table{border-collapse:collapse;width:100%;font-size:.86em;line-height:1.3;background:#fff}
.slide th,.slide td{border:1.5px solid var(--ink);padding:.22em .45em;text-align:left;vertical-align:top}
.slide th{background:var(--tint);font-weight:800}
.slide td.n,.slide th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.slide .none{color:var(--muted);font-weight:700;margin-top:.8em}
.co .ph.logo{background:var(--tint)}.co .ph.logo img{object-fit:contain;padding:8%}
.slide.charts{grid-template-columns:minmax(0,1fr)}
.slide .cohd{display:flex;align-items:center;gap:.6em;margin:.35em 0 .6em}
.slide .cohd img{width:2.6em;height:2.6em}.slide .cohd b{display:block;font-size:1.05em;line-height:1.15}.slide .cohd span{font-size:.82em;color:var(--muted);font-weight:700}
.slide .cg{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.7em 1em}
.slide .cg.two{grid-template-columns:repeat(2,minmax(0,1fr))}.slide .cg.two .cc svg{max-width:17em}
.slide .cc{min-width:0;display:flex;flex-direction:column}
.slide .cc .ct{font-size:.72em;font-weight:700;color:var(--muted);line-height:1.25;margin-bottom:.15em}
.slide .cc .ct b{color:var(--acc);text-transform:uppercase;letter-spacing:.04em;margin-right:.3em}
.slide .cc svg{display:block;width:100%;max-width:13em;height:auto;background:#fff;border:1.5px solid var(--ink);border-radius:.5em}
.slide .cc p{margin:.3em 0 0}
@media (max-width:700px) and (orientation:portrait){
  #slides{padding:10px 12px 12px}
  .slide,.slide.pic{grid-template-columns:minmax(0,1fr);grid-template-rows:minmax(0,38%) minmax(0,1fr);gap:12px}
  .slide.pic{grid-template-rows:minmax(0,1fr) auto}
  .slide.nopic{grid-template-rows:minmax(0,1fr)}
  .slide .photo img{inset:8px;width:calc(100% - 16px);height:calc(100% - 16px)}
  .slide .cg{grid-template-columns:repeat(2,minmax(0,1fr))}
  .bar{padding:6px 10px;gap:6px}.bar .ttl,.bar .fs{display:none}.bar button{padding:2px 10px}
}
@media (prefers-reduced-motion:reduce){.slide.on{animation:none}a.co,a.card{transition:none}}
"""

SECTION_JS = """
// Pick the column count that gives every tile the most room at a card-like shape,
// then lay each tile out photo-left (wide tiles) or photo-top (tall tiles);
// on landscape screens wide photo-left tiles win close calls (Mew prefers that look)
function fitTiles(){
  var g=document.querySelector('#tiles .grid');if(!g)return;
  var n=g.children.length,gap=parseFloat(getComputedStyle(g).rowGap)||14,W=g.clientWidth,H=g.clientHeight,b=null;
  for(var c=1;c<=n;c++){
    var r=Math.ceil(n/c),w=(W-(c-1)*gap)/c,h=(H-(r-1)*gap)/r,a=w/h;
    var s=w*h*Math.exp(-Math.abs(Math.log(a/1.6))*0.9)*(w<150?0.6:1)*(W>H&&w>=1.25*h?1.2:1);
    if(!b||s>b.s)b={c:c,r:r,w:w,h:h,s:s};
  }
  var hz=b.w>=1.25*b.h,tw=hz?b.w*0.58:b.w;
  g.className='grid '+(hz?'h':'v')+(b.h<170||b.w<150?' tight':'');
  g.style.gridTemplateColumns='repeat('+b.c+',minmax(0,1fr))';
  g.style.gridTemplateRows='repeat('+b.r+',minmax(0,1fr))';
  g.style.setProperty('--pw',Math.min(b.h-4,b.w*0.42)+'px');
  g.style.setProperty('--phh',Math.min(b.w*0.68,b.h*0.46)+'px');
  g.style.setProperty('--fs',Math.max(10.5,Math.min(13.5,tw/22)).toFixed(1)+'px');
}
var slides=[].slice.call(document.querySelectorAll('.slide')),cur=-1;
// Largest text size at which the whole profile fits its card, in one or two text columns
// (whichever reads bigger); scroll only if even the smallest size won't fit
function fitSlide(s){
  var t=s.querySelector('.txt'),b=s.querySelector('.body'),best={f:0,c2:false};
  s.classList.remove('scroll');
  [false,true].forEach(function(c2){
    if(c2&&(t.clientWidth<620||s.classList.contains('charts')))return;
    b.classList.toggle('c2',c2);
    var lo=12,hi=34;
    while(hi-lo>0.5){var m=(lo+hi)/2;t.style.setProperty('--f',m+'px');if(t.scrollHeight>t.clientHeight+1)hi=m;else lo=m;}
    if(lo>best.f+1)best={f:lo,c2:c2}; // two columns only when clearly bigger
  });
  b.classList.toggle('c2',best.c2);
  t.style.setProperty('--f',best.f+'px');
  if(t.scrollHeight>t.clientHeight+1)s.classList.add('scroll');
}
function show(i){
  slides.forEach(function(s,k){s.classList.toggle('on',k==i);});
  cur=i;fitSlide(slides[i]);
  document.querySelector('.count').textContent=(i+1)+' / '+slides.length;
  document.querySelector('.prev').disabled=i==0;
  document.querySelector('.next').disabled=i==slides.length-1;
}
// Tile view by default; #p<n> presents that company
function view(){
  var m=/^#(p\\d+)$/.exec(location.hash),i=m?slides.findIndex(function(s){return s.id==m[1];}):-1,r=document.documentElement;
  r.className=i<0?'tiles':'full';
  if(i<0){cur=-1;fitTiles();}else show(i);
}
function go(d){
  var i=cur+d;if(cur<0||i<0||i>=slides.length)return;
  history.replaceState(null,'','#'+slides[i].id);show(i);
}
document.querySelector('.prev').onclick=function(){go(-1);};
document.querySelector('.next').onclick=function(){go(1);};
var fsb=document.querySelector('.fs');
if(document.fullscreenEnabled)fsb.onclick=function(){document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen();};
else fsb.style.display='none';
document.addEventListener('fullscreenchange',function(){fsb.textContent=document.fullscreenElement?'Exit full screen':'Full screen';});
addEventListener('keydown',function(e){
  if(cur<0||e.altKey||e.ctrlKey||e.metaKey)return;
  if(['ArrowRight','PageDown',' '].indexOf(e.key)>=0){go(1);e.preventDefault();}
  else if(['ArrowLeft','PageUp'].indexOf(e.key)>=0){go(-1);e.preventDefault();}
  else if(e.key=='Escape'&&!document.fullscreenElement)location.hash='';
});
view();addEventListener('hashchange',view);
addEventListener('resize',function(){cur<0?fitTiles():fitSlide(slides[cur]);});
if(document.fonts)document.fonts.ready.then(function(){cur<0?fitTiles():fitSlide(slides[cur]);});
"""


def section_page(week, cfg, sec, data):
    code, lc = sec["code"], sec["code"].lower()
    posts = data["posts"]
    noun, one = cfg.get("noun", "companies"), cfg.get("one", "company")
    tiles, slides = [], []
    for i, p in enumerate(posts):
        tint = TINTS[i % len(TINTS)]
        c = company_of(p) if "aspects" in p else None
        if "aspects" in p:
            # Week 14 company version: the logo stands in for the photo; the slide shows the six charts + sentences
            aspects = companies()["aspects"]
            det = "".join(f'<p><b>{esc(aspects[i])}</b> {esc(t)}</p>' for i, t in zip(shown_aspects(p), p["aspects"]) if t)
            img_t = f'<span class="ph logo"><img src="{logo_src(c)}" alt=""></span>' if c else ""
            tiles.append(
                f'<a class="co" href="#p{p["n"]}" style="--tint:{tint}">{img_t}'
                f'<span class="tx"><span class="nm">{esc(p["company"])}</span>'
                + (f'<span class="by">{esc(c["name"])}</span>' if c else "") +
                f'<span class="det">{det}</span><span class="more">Present ▶</span></span></a>')
            head = (f'<div class="cohd"><img src="{logo_src(c)}" alt=""><div><b>{esc(c["name"])}</b><span>{esc(c["kind"])}</span></div></div>'
                    if c else "")
            slides.append(
                f'<article class="slide nopic charts" id="p{p["n"]}" style="--tint:{tint}"><div class="txt card">'
                f'<h2 class="dsp">{esc(p["company"])}</h2>{head}<div class="body">{company_slide_body(p, c)}</div></div></article>')
            continue
        tagline, secs = parse(p["text"], p["company"])
        has_text = bool(secs or tagline)
        img_t = f'<span class="ph"><img src="thumbs/{lc}-{p["n"]}.jpg" alt=""></span>' if p["photo"] else ""
        det = excerpt_html(tagline, secs) if has_text else "The details are in the picture."
        tiles.append(
            f'<a class="co{"" if has_text else " pic"}" href="#p{p["n"]}" style="--tint:{tint}">{img_t}'
            f'<span class="tx"><span class="nm">{esc(p["company"])}</span>'
            + (f'<span class="by">by <span>{esc(p["nick"])}</span></span>' if p["nick"] != p["company"] else "") +
            f'<span class="det">{det}</span><span class="more">Present ▶</span></span></a>')
        photo = (f'<div class="photo card"><img src="img/{lc}-{p["n"]}.jpg" alt="{esc(p["company"])}" loading="lazy"></div>'
                 if p["photo"] else "")
        body = full_html(tagline, secs) if has_text else '<p class="none">The details are in the picture.</p>'
        kind = "" if p["photo"] and has_text else (" pic" if p["photo"] else " nopic")
        slides.append(
            f'<article class="slide{kind}" id="p{p["n"]}" style="--tint:{tint}">{photo}<div class="txt card">'
            f'<h2 class="dsp">{esc(p["company"])}</h2>'
            + (f'<div class="by">by <span>{esc(p["nick"])}</span></div>' if p["nick"] != p["company"] else "") +
            f'<div class="body">{body}</div></div></article>')
    day = data["saved"].split(" at ")[0]
    page = f"""<!doctype html>
<html lang="en" class="tiles"><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ladpet · {esc(cfg["short"])} · {code}</title>
<script>document.documentElement.className=/^#p\\d+$/.test(location.hash)?'full':'tiles'</script>
{FONTS}
<style>{BASE_CSS}{SECTION_CSS}:root{{--acc:{ACCENT.get(code, "#6d4aff")}}}</style></head><body>
<header class="top"><div class="row"><a class="pill" href="./">← All sections</a><span class="pill">{cfg.get("course", "GE5072")} · Ladpet</span></div>
<h1 class="dsp"><span class="sticker">{code}</span> {esc(cfg["activity"])}</h1>
<p>{esc(day)} · {len(posts)} {noun}</p></header>
<section id="tiles"><div class="hint">Tap a {one} to <b>present</b> it to the class.</div><div class="grid">
{chr(10).join(tiles)}
</div></section>
<nav class="bar"><a class="pill" href="#">← All {noun}</a><span class="ttl dsp"><span class="sticker">{code}</span>{esc(cfg["activity"])}</span>
<span class="sp"></span><button class="prev" aria-label="Previous {one}">◀</button><span class="count"></span>
<button class="next" aria-label="Next {one}">▶</button><button class="fs">Full screen</button></nav>
<section id="slides">
{chr(10).join(slides)}
</section>
<script>{SECTION_JS}</script>
</body></html>
"""
    (ROOT / week / f"{lc}.html").write_text(page, encoding="utf-8")


# ---------- index ----------

INDEX_CSS = """
html,body{height:100%;overflow:hidden}
body{display:flex;flex-direction:column;height:100dvh}
main{flex:1;min-height:0;display:flex;flex-direction:column;gap:12px;padding:14px 18px 10px;width:100%;max-width:1840px;margin:0 auto}
.boards{flex:1;min-height:0;display:grid;gap:16px;grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:minmax(0,1fr)}
a.card{display:flex;flex-direction:column;min-width:0;min-height:0;padding:10px 12px 12px;container-type:inline-size}
.hd{flex:none;display:flex;align-items:center;gap:10px;margin-bottom:9px;min-width:0;white-space:nowrap;overflow:hidden;padding:3px 3px 4px 2px}
.hd .sticker{background:var(--acc);color:#fff;font-size:20px;font-family:'Fredoka',sans-serif}
.hd .n{font-weight:800;font-size:13px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;min-width:0}
.hd .go{margin-left:auto;flex:none;background:var(--ink);color:#fff;border-radius:999px;padding:3px 12px;font-weight:800;font-size:13px}
a.card:hover .go{background:var(--acc)}
@container (max-width:250px){.hd .n{display:none}}
.mini{flex:1;min-height:0;display:grid;gap:8px;grid-template-columns:repeat(auto-fill,minmax(90px,1fr));overflow:hidden}
.mc{display:flex;flex-direction:column;min-width:0;min-height:0;border:2px solid var(--ink);border-radius:10px;overflow:hidden;background:#fff}
.mc .ph{flex:1;min-height:0;position:relative;background:var(--tint);border-bottom:2px solid var(--ink)}
.mc .ph .ini{position:absolute;inset:0;display:grid;place-items:center;font:600 26px 'Fredoka','Sarabun',sans-serif;color:var(--ink);opacity:.55}
.mc .ph img{position:absolute;inset:4px;width:calc(100% - 8px);height:calc(100% - 8px);object-fit:contain;border-radius:5px}
.mc .nm{flex:none;margin:4px 5px;height:2.5em;overflow-wrap:break-word;font-size:var(--fs,12px);font-weight:800;line-height:1.25;text-align:center;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.soon{flex:none;display:grid;gap:10px;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}
.soon .card{display:flex;align-items:center;gap:10px;padding:7px 10px;border-style:dashed;box-shadow:none;background:rgba(255,255,255,.75);min-width:0}
.soon .sticker{background:#fff;color:var(--acc);font-size:17px;font-family:'Fredoka',sans-serif;box-shadow:2px 2px 0 var(--ink)}
.soon .w{font-size:12px;font-weight:700;color:var(--muted);line-height:1.3;white-space:nowrap;min-width:0;overflow:hidden;text-overflow:ellipsis}
.soon .w b{display:block;color:var(--ink);font-weight:800}
@media (max-width:560px){header.top p{display:none}main{padding:10px 12px 8px;gap:10px}.boards{gap:12px}.soon{gap:8px;grid-template-columns:repeat(2,minmax(0,1fr))}
  .soon .sticker{font-size:15px;padding:0 6px}.soon .w{font-size:11px;white-space:normal}}
"""

# Once every section has a board the index scrolls instead: one band per section,
# company tiles at a fixed, readable size (no fitting script)
SCROLL_CSS = """
html,body{height:auto;overflow:visible}
body{display:block;min-height:100dvh}
main{display:block;padding:18px 18px 12px}
.boards{display:flex;flex-direction:column;gap:20px}
a.card{padding:12px 14px 14px}
.hd{margin-bottom:11px}
.hd .sticker{font-size:22px}
.hd .n{font-size:14px}
.mini{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(max(130px,9vw),1fr));overflow:visible}
.mc .ph{flex:none;aspect-ratio:1}
.mc .nm{font-size:14px;margin:6px 7px}
@media (max-width:560px){main{padding:12px 12px 8px}.boards{gap:16px}a.card{padding:10px 10px 12px}
  .mini{gap:8px;grid-template-columns:repeat(3,minmax(0,1fr))}.mc .nm{font-size:12px;margin:4px 5px}}
"""

FIT_INDEX = """
// Column count that gives each company the biggest photo inside a box
function best(n,W,H){
  var gap=8,b=null;
  for(var c=1;c<=n;c++){
    var r=Math.ceil(n/c),w=(W-(c-1)*gap)/c,h=(H-(r-1)*gap)/r;
    var fs=Math.max(10,Math.min(14,w*0.085)),side=Math.min(w-4,h-2.5*1.25*fs-14);
    var score=w<70?side*0.75:side; // narrow cells cut the names
    if(!b||score>b.score)b={c:c,r:r,score:score,fs:fs};
  }
  return b;
}
function fitGrid(g){
  var b=best(g.children.length,g.clientWidth,g.clientHeight);
  g.style.gridTemplateColumns='repeat('+b.c+',minmax(0,1fr))';
  g.style.gridTemplateRows='repeat('+b.r+',minmax(0,1fr))';
  g.style.setProperty('--fs',b.fs.toFixed(1)+'px');
}
// Lay the sections out so the smallest photo on the page is as big as possible
function fit(){
  var m=document.querySelector('.boards');if(!m||!m.children.length)return;
  var cards=[].slice.call(m.children),S=cards.length,gap=parseFloat(getComputedStyle(m).rowGap)||16,W=m.clientWidth,H=m.clientHeight,pick=null;
  for(var C=1;C<=S;C++){
    var R=Math.ceil(S/C),w=(W-(C-1)*gap)/C-28,h=(H-(R-1)*gap)/R-26-46,worst=Infinity;
    cards.forEach(function(k){worst=Math.min(worst,best(k.querySelector('.mini').children.length,w,h).score);});
    if(w<200)worst*=0.8; // squeezed cards cut the header and names
    if(!pick||worst>pick.worst)pick={C:C,worst:worst};
  }
  m.style.gridTemplateColumns='repeat('+pick.C+',minmax(0,1fr))';
  m.querySelectorAll('.mini').forEach(fitGrid);
}
fit();addEventListener('resize',fit);
"""


def index_page(week, cfg, datas):
    boards, soon = [], []
    for sec in cfg["sections"]:
        code, lc = sec["code"], sec["code"].lower()
        acc = ACCENT.get(code, "#6d4aff")
        data = datas.get(code)
        if data:
            cells = "\n".join(
                f'<span class="mc" style="--tint:{TINTS[i % len(TINTS)]}"><span class="ph">'
                + (f'<img src="thumbs/{lc}-{p["n"]}.jpg" alt="">' if p["photo"] else f'<img src="{logo_src(company_of(p))}" alt="">' if company_of(p) else f'<span class="ini">{esc(p["company"][:1].upper())}</span>')
                + f'</span><span class="nm">{esc(p["company"])}</span></span>'
                for i, p in enumerate(data["posts"]))
            boards.append(f'<a class="card" href="{lc}.html" style="--acc:{acc}"><span class="hd">'
                          f'<span class="sticker">{code}</span><span class="n">{len(data["posts"])} {cfg.get("noun", "companies")}</span>'
                          f'<span class="go">Open board →</span></span><span class="mini">\n{cells}\n</span></a>')
        else:
            soon.append(f'<div class="card" style="--acc:{acc}"><span class="sticker">{code}</span>'
                        f'<span class="w"><b>Coming soon</b>{esc(sec["class"])}</span></div>')
    soon_html = '<div class="soon">' + "\n".join(soon) + "</div>" if soon else ""
    scroll = not soon
    page = f"""<!doctype html>
<html lang="en"{' class="scroll"' if scroll else ''}><head><meta charset="utf-8"><meta name="robots" content="noindex"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ladpet · {esc(cfg["short"])}</title>
{FONTS}
<style>{BASE_CSS}{INDEX_CSS}{SCROLL_CSS if scroll else ''}</style></head><body>
<header class="top"><div class="row"><span class="pill">{cfg.get("course", "GE5072")} · Ladpet</span></div>
<h1 class="dsp">{esc(cfg["title"])}</h1>
<p>{esc(cfg["blurb"])} Tap a section to open its board.</p></header>
<main>
<div class="boards">
{chr(10).join(boards)}
</div>
{soon_html}
</main>
<footer>Saved from Ladpet ({cfg.get("course", "GE5072")}) · names are the nicknames students chose.</footer>
{'' if scroll else f'<script>{FIT_INDEX}</script>'}
</body></html>
"""
    (ROOT / week / "index.html").write_text(page, encoding="utf-8")


def walls_manifest():
    """walls.json: every saved board (and live wall code, sections.json "wall") for the Ladpet host page's
    "Your walls" list. Covers all weeks, so any week's build refreshes it."""
    from datetime import datetime
    rows = []
    for f in sorted(ROOT.glob("*/sections.json")):
        week = f.parent.name
        cfg = json.loads(f.read_text(encoding="utf-8"))
        year = re.search(r"\b(20\d\d)\b", cfg.get("blurb", ""))
        year = int(year.group(1)) if year else datetime.now().year
        for sec in cfg["sections"]:
            lc = sec["code"].lower()
            board = (ROOT / week / "data" / f"{lc}.json").exists()
            if not board and not sec.get("wall"):
                continue
            m = re.match(r"\w+ (\d+) (\w+) · (\d+):(\d+)", sec.get("class", ""))
            when = (datetime.strptime(f"{m.group(1)} {m.group(2)} {year} {m.group(3)}:{m.group(4)}", "%d %b %Y %H:%M")
                    .strftime("%Y-%m-%dT%H:%M:00+07:00")) if m else None
            when = sec.get("when") or when
            # the Ladpet host page puts "GE5071 BS11" in its GE5071 folder, a bare code in the GE5072 folder
            code = f'{cfg["course"]} {sec["code"]}' if cfg.get("course", "GE5072") != "GE5072" else sec["code"]
            row = {"week": week, "section": code, "title": cfg["title"], "when": when}
            if board:
                row["board"] = f"{week}/{lc}.html"
            if sec.get("wall"):
                row["wall"] = sec["wall"]
            rows.append(row)
    rows.sort(key=lambda r: r["when"] or "", reverse=True)
    (ROOT / "walls.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def build(week):
    cfg = json.loads((ROOT / week / "sections.json").read_text(encoding="utf-8"))
    datas = {}
    for sec in cfg["sections"]:
        f = ROOT / week / "data" / f"{sec['code'].lower()}.json"
        if f.exists():
            datas[sec["code"]] = json.loads(f.read_text(encoding="utf-8"))
            section_page(week, cfg, sec, datas[sec["code"]])
    index_page(week, cfg, datas)
    walls_manifest()


def main():
    build(sys.argv[1])


if __name__ == "__main__":
    main()
