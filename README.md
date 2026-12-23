# Talk vs Capex

**Do the biggest emitters spend what their climate plans promise?** Twelve companies, each pledge scored against the capital spending behind it, with every number quoted from the company's own documents.

<a href="https://aidandu19.github.io/talk-vs-capex/"><img alt="The loudest climate pledges have the widest gaps: talk and capex scores for eight companies, BP and Shell furthest apart" src="docs/img/hero.png"></a>

**[Open the live page](https://aidandu19.github.io/talk-vs-capex/)** · [What it finds](#what-it-finds-data-as-of-7-dec-2026) · [How it works](#how-it-works)

Twelve high-emitting companies across oil and gas, utilities, steel and cement all have a net zero goal. For each one I read the latest transition plan and capital spending plan, then scored two things with fixed rules:

- **Talk (0-100):** how strong the pledge sounds. Net zero year, whether it covers customers' emissions (scope 3), firm target or "ambition", and whether there is a real 2030 step.
- **Capex (0-100):** how much of the money backs it. The share of capex the company itself labels low-carbon, whether it publishes that split at all, plans to grow fossil supply, and recent cuts to targets or green budgets.

The gap is talk minus capex.

## What it finds (data as of 7 Dec 2026)

- Shell and BP have two of the strongest pledges and two of the widest gaps. Under a quarter of their capex is low-carbon, and BP cut that budget by over $5bn a year in 2025.
- Four of twelve (Chevron, Southern, NextEra, Holcim) publish no low-carbon share of spending, so the pledge cannot be checked against the money.
- ExxonMobil is the most consistent oil major: a weak pledge and a small green budget. It still cut its lower-emission plan from up to $30bn to about $20bn.
- RWE is the only company spending most of its capex on clean power (94% EU taxonomy-aligned).
- Nine of twelve cut a target or a green budget since 2024. Ten plan more fossil supply.

Every score opens to its evidence:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/evidence-dark.png">
  <img alt="Shell's card: pledge, spending, recent changes, the quote and the points behind each score" src="docs/img/evidence-light.png" width="560">
</picture>

## Why I built it

Transition plans are now a standard input for allocators, lenders and regulators (ISSB, the UK TPT, the EU's CSRD). Most of the language in them is hard to test. Capital spending is the one place a company has to put money where its mouth is, so I lined the two up.

## How it works

There is no model in the scoring, on purpose. Two people running the rules on the same documents get the same answer.

```
data/companies.json   every input, with the quote and source link next to it
tvc/score.py          fixed scoring rules (no model in the loop)
tvc/page.py           builds site/index.html
tests/                checks the rules and that every row is sourced
```

```
python -m tvc.score   # print the ranking
python -m tvc.page    # rebuild the page
python -m pytest -q
```

Every figure comes from the company's own report, plan or results release. Where a share is worked out from two published numbers it is marked as an estimate. Companies define "low-carbon" differently, so the shares are their own claims, not a common standard.

Not investment advice.
