# Sales overview

Orders and revenue by region, for the regional sales leads. Scope and decisions are in [BRIEF.md](BRIEF.md).

## Open it

From this folder, run:

```
python3 -m http.server 8000
```

Then open http://localhost:8000 in a browser. Opening `index.html` directly from disk will not load the data.

## Update the data

1. Save the new export in `raw/` (it is never published or committed).
2. From this folder, run `python3 scripts/build_data.py raw/<export file>`. It writes `data/dashboard.json`, the only file the page reads, and prints how many rows it dropped and why.
3. Reload the page.

The export needs the columns `date, region, orders, revenue`. Set `IS_SAMPLE = False` in `scripts/build_data.py` once it is real data.

## Publish

Only these go online: the `.html` pages, `js/`, `styles/`, `vendor/` and `data/`. Never `raw/`, `scripts/`, `BRIEF.md` or `.review/`.

## What each item shows

| ID | Item | Code |
|----|------|------|
| K1 | Revenue, last 30 days, vs the previous 30 | `renderK1Revenue` in `js/panels.js` |
| K2 | Orders, last 30 days, vs the previous 30 | `renderK2Orders` |
| K3 | Average order value, last 30 days | `renderK3AverageOrderValue` |
| C1 | Revenue per week, last 26 complete weeks | `renderC1RevenuePerWeek` |
| C2 | Average daily revenue by day of week, last 12 weeks | `renderC2RevenueByWeekday` |
| T1 | Weekly summary, last 12 complete weeks | `renderT1WeeklySummary` |
| F1 | Region filter, applies to every item | `js/main.js` |

Colors, fonts and sizes are in `styles/tokens.css`. Chart.js 4.6.3 (MIT license) is in `vendor/`.
