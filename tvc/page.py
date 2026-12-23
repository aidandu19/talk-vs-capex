"""Build site/index.html from data/companies.json and the scores."""
import html
from pathlib import Path
from statistics import median

from tvc.score import load, scores, TALK_POINTS, CAPEX_POINTS, SHARE_CAP

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "index.html"
CSS = (Path(__file__).parent / "page.css").read_text()

SECTOR_COLOUR = {"Oil and gas": "var(--c-oil)", "Utility": "var(--c-utility)", "Steel": "var(--c-steel)", "Cement": "var(--c-cement)"}
SCOPE_TEXT = {"includes_scope3": "Includes customers' emissions (scope 3)",
              "scope12": "Own operations only (scope 1 and 2)",
              "scope1": "Direct emissions only (scope 1)", "unclear": "Scope not stated"}
LABEL_SIDE = {"shell": "below", "equinor": "above", "totalenergies": "below", "bp": "below", "duke": "left"}

e = html.escape


def scatter(rows):
    W, H, L, B, T, R = 560, 440, 52, 46, 16, 16
    pw, ph = W - L - R, H - T - B
    x = lambda v: L + v / 100 * pw
    y = lambda v: T + ph - v / 100 * ph
    g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Talk score against capex score">']
    g.append(f'<polygon points="{x(0)},{y(0)} {x(100)},{y(100)} {x(100)},{y(0)}" class="gapzone"/>')
    for v in range(0, 101, 25):
        g.append(f'<line x1="{x(v)}" y1="{y(0)}" x2="{x(v)}" y2="{y(100)}" class="grid"/>')
        g.append(f'<line x1="{x(0)}" y1="{y(v)}" x2="{x(100)}" y2="{y(v)}" class="grid"/>')
        g.append(f'<text x="{x(v)}" y="{y(0)+18}" class="tick" text-anchor="middle">{v}</text>')
        g.append(f'<text x="{x(0)-8}" y="{y(v)+4}" class="tick" text-anchor="end">{v}</text>')
    g.append(f'<line x1="{x(0)}" y1="{y(0)}" x2="{x(100)}" y2="{y(100)}" class="diag"/>')
    g.append(f'<text x="{x(30)}" y="{y(36)}" class="zone" transform="rotate(-38 {x(30)} {y(36)})">capex matches talk</text>')
    g.append(f'<text x="{x(97)}" y="{y(4)}" class="zone zone-gap" text-anchor="end">talks more than it spends</text>')
    g.append(f'<text x="{L+pw/2}" y="{H-6}" class="axis" text-anchor="middle">Talk score (how strong the pledge sounds)</text>')
    g.append(f'<text transform="translate(14 {T+ph/2}) rotate(-90)" class="axis" text-anchor="middle">Capex score (how much money backs it)</text>')
    for r in rows:
        if not r["checkable"]:
            continue
        cx, cy, col = x(r["talk"]), y(r["capex"]), SECTOR_COLOUR[r["sector"]]
        side = LABEL_SIDE.get(r["id"], "right")
        tx, ty, anc = (cx + 10, cy + 4, "start") if side == "right" else (cx - 10, cy + 4, "end") if side == "left" else (cx, cy - 12, "middle") if side == "above" else (cx, cy + 20, "middle")
        g.append(f'<a href="#{r["id"]}"><circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" style="fill:{col}"><title>{e(r["name"])}: talk {r["talk"]}, capex {r["capex"]}, gap {r["gap"]:+d}</title></circle>'
                 f'<text x="{tx:.1f}" y="{ty:.1f}" class="lbl" text-anchor="{anc}">{e(r["name"])}</text></a>')
    g.append("</svg>")
    return "".join(g)


def gap_rows(rows):
    """The opening chart: talk and capex on one line per company, widest gap first."""
    out = []
    for r in rows:
        lo, hi = sorted((r["talk"], r["capex"]))
        out.append(f'<a class="gaprow" href="#{r["id"]}" aria-label="{e(r["name"])}: talk {r["talk"]}, capex {r["capex"]}, gap {r["gap"]:+d}">'
                   f'<b>{e(r["name"])}</b><span class="track"><i class="span" style="left:{lo}%;width:{hi - lo}%"></i>'
                   f'<i class="capex" style="left:{r["capex"]}%"></i><i class="talk" style="left:{r["talk"]}%"></i></span>'
                   f'<span class="g">{gapfmt(r)}</span></a>')
    return "".join(out)


def share_bars(companies):
    rows = sorted(companies, key=lambda c: -(c["spend"]["pct_low_carbon"] if c["spend"]["pct_low_carbon"] is not None else -1))
    out = ['<div class="bars">']
    for c in rows:
        p = c["spend"]["pct_low_carbon"]
        col = SECTOR_COLOUR[c["sector"]]
        if p is None:
            bar = '<span class="nobar">not published</span>'
        else:
            cls = "bar est" if c["spend"]["estimate"] else "bar"
            bar = f'<span class="{cls}" style="width:{p}%;--c:{col}"></span><span class="val">{p:g}%{" *" if c["spend"]["estimate"] else ""}</span>'
        out.append(f'<div class="brow"><a href="#{c["id"]}" class="bname">{e(c["name"])}</a><div class="btrack">{bar}</div></div>')
    out.append('</div><p class="note">* worked out from two published numbers (see the company card). Hatched bars are estimates.</p>')
    return "".join(out)


def parts_table(r):
    tp, cp = r["talk_parts"], r["capex_parts"]
    lab = {"year": "Net zero year", "scope": "Scope covered", "status": "Firm or ambition", "interim": "2030 target",
           "share": "Low-carbon share", "disclosed": "Publishes a split", "no_growth": "No fossil growth", "not_weakened": "Not weakened"}
    t = "".join(f"<li><span>{lab[k]}</span><b>{v:g}/{TALK_POINTS[k]}</b></li>" for k, v in tp.items())
    c = "".join(f"<li><span>{lab[k]}</span><b>{v:g}/{CAPEX_POINTS[k]}</b></li>" for k, v in cp.items())
    return f'<div class="parts"><div><h4>Talk {r["talk"]}</h4><ul>{t}</ul></div><div><h4>Capex {r["capex"]}</h4><ul>{c}</ul></div></div>'


def card(c, r):
    t, s = c["talk"], c["spend"]
    col = SECTOR_COLOUR[c["sector"]]
    gap = f'<span class="gap">gap {gapfmt(r)}</span>' if r["checkable"] else '<span class="gap none">no number to check</span>'
    pledge = f'Net zero by {t["net_zero_year"]}' if t["net_zero_year"] else "No net zero pledge"
    pledge += f' ({"a firm target" if t["status"] == "firm" else "an ambition"})'
    share = f'{s["pct_low_carbon"]:g}% low-carbon' if s["pct_low_carbon"] is not None else "Low-carbon share not published"
    facts = [("Pledge", pledge), ("Covers", SCOPE_TEXT[t["scope"]]), ("2030 step", t["interim"] or "None set"),
             ("Spend", f'{share}. {s["basis"]}'), ("Fossil growth", s["fossil_growth"] or "None planned in the documents read"),
             ("Recent change", s["weakened"] or "No cut found")]
    dl = "".join(f"<dt>{k}</dt><dd>{e(v)}</dd>" for k, v in facts)
    qs = "".join(f'<blockquote>"{e(q["text"])}"<cite>{e(q["where"])}</cite></blockquote>' for q in c["quotes"])
    src = "".join(f'<li><a href="{e(x["url"])}" rel="noopener">{e(x["title"])}</a> <span>{e(x["date"])}</span></li>' for x in c["sources"])
    return (f'<article class="card" id="{c["id"]}" data-sector="{e(c["sector"])}"><header><span class="dot" style="background:{col}"></span>'
            f'<h3>{e(c["name"])}</h3><span class="sec">{e(c["sector"])}, {e(c["hq"])}</span>{gap}</header>'
            f'<dl>{dl}</dl>{qs}{parts_table(r)}<details><summary>Sources</summary><ul class="src">{src}</ul></details></article>')


def gapfmt(r):
    return f"{r['gap']:+d}".replace("-", "\u2212")


def build():
    data = load()
    comp = {c["id"]: c for c in data["companies"]}
    rows = scores(data)
    checkable = [r for r in rows if r["checkable"]]
    unchecked = [r for r in rows if not r["checkable"]]
    shares = [c["spend"]["pct_low_carbon"] for c in comp.values() if c["spend"]["pct_low_carbon"] is not None]
    growing = sum(1 for c in comp.values() if c["spend"]["fossil_growth"])
    weakened = sum(1 for c in comp.values() if c["spend"]["weakened"])
    top = checkable[0]
    kpis = [(len(comp), "high emitters read"), (f"{median(shares):.0f}%", "median low-carbon share of capex"),
            (f"{len(unchecked)} of {len(comp)}", "publish no split you can check"), (f"{weakened} of {len(comp)}", "cut a target or green budget since 2024")]
    kpi_html = "".join(f'<div class="kpi"><b>{v}</b><span>{l}</span></div>' for v, l in kpis)
    findings = [
        f'<b>Shell and BP have the widest gaps.</b> {comp["shell"]["name"]} and {comp["bp"]["name"]} score {next(r["talk"] for r in rows if r["id"]=="shell")} and {next(r["talk"] for r in rows if r["id"]=="bp")} on talk, but put under a quarter of capex into low-carbon. BP cut that budget by over $5bn a year in 2025.',
        f'<b>{len(unchecked)} of {len(comp)} give you nothing to check.</b> {", ".join(r["name"] for r in unchecked[:-1])} and {unchecked[-1]["name"]} publish a net zero goal but no low-carbon share of spending. NextEra has the strongest pledge in that group and its December 2025 investor deck is about gas.',
        f'<b>ExxonMobil is the most consistent oil major.</b> A weak pledge and a small green budget means a small gap. It still cut its lower-emission plan from up to $30bn to about $20bn.',
        f'<b>RWE is the only one spending most of its capex on clean power.</b> 94% is taxonomy-aligned, and it is the only one with a 2040 date. It still plans new gas plants and paused US offshore wind.',
        f'<b>{growing} of {len(comp)} plan more fossil supply.</b> New fields, LNG, gas plants or coal units kept open longer.',
    ]
    fhtml = "".join(f"<li>{f}</li>" for f in findings)
    nonum = "".join(f'<a class="chip" href="#{r["id"]}"><span class="dot" style="background:{SECTOR_COLOUR[r["sector"]]}"></span>{e(r["name"])}<b>talk {r["talk"]}</b></a>' for r in unchecked)
    legend = "".join(f'<span><i class="dot" style="background:{c}"></i>{s}</span>' for s, c in SECTOR_COLOUR.items())
    cards = "".join(card(comp[r["id"]], r) for r in rows)
    method_t = "".join(f"<li>{k}: {v} points</li>" for k, v in TALK_POINTS.items())
    method_c = "".join(f"<li>{k}: {v} points</li>" for k, v in CAPEX_POINTS.items())
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Talk vs Capex</title><meta name="description" content="Do the biggest emitters spend what their climate plans promise?">
<link rel="stylesheet" href="house.css">
<style>{CSS}</style></head><body class="hs">
<header class="hs-bar"><b>Talk vs Capex</b><nav><a href="https://github.com/aidandu19/talk-vs-capex">Source</a><a href="https://github.com/aidandu19">Aidan Du Preez</a></nav></header>
<section class="hs-field"><div class="hero">
<div><h1>The loudest climate pledges have the widest gaps</h1>
<p class="hs-lede">Twelve of the world's biggest emitters have a net zero goal. I read each one's transition plan and spending plan, then scored how strong the pledge sounds against how much capex backs it. Fixed rules, and every number comes from the company's own documents.</p></div>
<div><div class="gaps">{gap_rows(checkable)}</div><p class="key"><span><i></i>Talk score</span><span><i class="r"></i>Capex score</span><span>Both out of 100. Pick a company for its evidence.</span></p></div>
</div><div class="kpis">{kpi_html}</div></section>
<main>
<section class="hs-band"><h2>What stands out</h2><ol class="findings">{fhtml}</ol></section>
<section class="hs-band"><div class="grid2"><div><h2>Talk against capex</h2><div class="legend">{legend}</div>{scatter(rows)}
<p class="note">Below the line, the pledge is stronger than the spending behind it. Click a dot for the evidence.</p>
<h3 class="sub">No number to check</h3><div class="chips">{nonum}</div></div>
<div><h2>Share of capex labelled low-carbon</h2>{share_bars(list(comp.values()))}</div></div></section>
<section class="hs-band"><h2>Company by company</h2><div class="filters" role="group" aria-label="Filter by sector"><button class="on" data-f="all">All</button>{"".join(f'<button data-f="{s}">{s}</button>' for s in SECTOR_COLOUR)}</div>
<div class="cards">{cards}</div></section>
<section class="hs-band"><div class="method"><h2>How the scores work</h2>
<div><p>Talk (0-100) rewards an earlier net zero year, covering customers' emissions (scope 3), a firm target rather than an "ambition", and a 2030 step in absolute terms (an intensity-only step earns less).</p><ul>{method_t}</ul></div>
<div><p>Capex (0-100) rewards the share of capital spending the company itself labels low-carbon, renewable or taxonomy-aligned (full marks at {SHARE_CAP}%), publishing that split at all, no plans to grow fossil supply, and no recent cut to targets or green budgets.</p><ul>{method_c}</ul></div>
<p class="wide">Gap = talk minus capex, only where a low-carbon share is published. Companies define "low-carbon" differently, so treat the shares as their own claims, not a common standard. Data as of {data["as_of"]}. Source code and data: <a href="https://github.com/aidandu19/talk-vs-capex">github.com/aidandu19/talk-vs-capex</a>.</p></div></section>
</main>
<footer class="hs-foot">
  <ul>
    <li><a href="https://aidandu19.github.io/diligence-receipts/"><b>Receipts</b>Diligence answers that carry proof</a></li>
    <li><a href="https://aidandu19.github.io/green-bond-checker/"><b>Green Bond Claim Checker</b>100 frameworks, read page by page</a></li>
    <li><a href="https://aidandu19.github.io/climate-emulator-stress/"><b>Heat and Value</b>44 years of weather, replayed warmer</a></li>
    <li><a href="https://aidandu19.github.io/poker-lab/"><b>Poker Lab</b>How long until skill shows</a></li>
    <li><a href="https://github.com/aidandu19/isotherm"><b>isotherm</b>A climate-finance analyst in the terminal</a></li>
  </ul>
  <p>Built by Aidan Du Preez. Not investment advice.</p>
</footer>
<script>
document.querySelectorAll('.filters button').forEach(b=>b.onclick=()=>{{
 document.querySelectorAll('.filters button').forEach(x=>x.classList.toggle('on',x===b));
 document.querySelectorAll('.card').forEach(c=>c.hidden=!(b.dataset.f==='all'||c.dataset.sector===b.dataset.f));}});
</script></body></html>"""
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(page)
    return OUT


if __name__ == "__main__":
    print(build())
