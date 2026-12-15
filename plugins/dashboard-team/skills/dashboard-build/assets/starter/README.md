# Sales overview

Orders and revenue by region, for the regional sales leads. Scope and decisions are in [BRIEF.md](BRIEF.md).

## Open it

From this folder, run:

```
python3 -m http.server 8000
```

Then open http://localhost:8000 in a browser. Opening `index.html` directly from disk will not load the data.

## Update the data

Replace `data/sample.csv` with a file that has the same columns (`date, region, orders, revenue`, dates as `YYYY-MM-DD`). If the file name changes, update `dataUrl` in `js/main.js`, and set `isSampleData` to `false` once it is real data.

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
