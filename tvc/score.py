"""Score each company's climate talk against its capital spending.

Fixed rules, no model in the loop. Both scores run 0-100.

Talk: how strong the pledge sounds on paper.
Capex: how much of the money backs it.
Gap: talk minus capex. Only scored when the company publishes a
low-carbon share of its spending; otherwise it lands in "no number".
"""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "companies.json"

TALK_POINTS = {"year": 30, "scope": 25, "status": 20, "interim": 25}
CAPEX_POINTS = {"share": 50, "disclosed": 10, "no_growth": 20, "not_weakened": 20}
SHARE_CAP = 50  # a 50% low-carbon share earns full marks

SCOPE_POINTS = {"includes_scope3": 25, "scope12": 12, "scope1": 6, "unclear": 6}


def year_points(year):
    if not year:
        return 0
    if year <= 2040:
        return 30
    if year <= 2045:
        return 27
    if year <= 2050:
        return 24
    return 10


def talk_score(t):
    parts = {
        "year": year_points(t.get("net_zero_year")),
        "scope": SCOPE_POINTS.get(t.get("scope"), 0),
        "status": 20 if t.get("status") == "firm" else 10 if t.get("status") == "ambition" else 0,
        "interim": 0 if not t.get("interim") else 25 if t.get("interim_kind") == "absolute" else 15,
    }
    return sum(parts.values()), parts


def capex_score(s):
    pct = s.get("pct_low_carbon")
    parts = {
        "share": 0 if pct is None else round(min(pct, SHARE_CAP) / SHARE_CAP * CAPEX_POINTS["share"], 1),
        "disclosed": 0 if pct is None else CAPEX_POINTS["disclosed"],
        "no_growth": 0 if s.get("fossil_growth") else CAPEX_POINTS["no_growth"],
        "not_weakened": 0 if s.get("weakened") else CAPEX_POINTS["not_weakened"],
    }
    return round(sum(parts.values())), parts


def score(c):
    talk, tp = talk_score(c["talk"])
    capex, cp = capex_score(c["spend"])
    checkable = c["spend"].get("pct_low_carbon") is not None
    return {
        "id": c["id"], "name": c["name"], "sector": c["sector"],
        "talk": talk, "capex": capex, "gap": talk - capex if checkable else None,
        "checkable": checkable, "talk_parts": tp, "capex_parts": cp,
    }


def load(path=DATA):
    return json.loads(Path(path).read_text())


def scores(data=None):
    data = data or load()
    rows = [score(c) for c in data["companies"]]
    return sorted(rows, key=lambda r: (r["gap"] is None, -(r["gap"] or 0)))


def main():
    for r in scores():
        gap = "no number" if r["gap"] is None else f"{r['gap']:+d}"
        print(f"{r['name']:<18} talk {r['talk']:>3}  capex {r['capex']:>3}  gap {gap}")


if __name__ == "__main__":
    main()
