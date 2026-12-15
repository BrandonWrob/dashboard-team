# Charts

## Pick the chart from the question

| The question is about... | Use | Not |
|---|---|---|
| Change over time | Line chart (bars if fewer than ~8 periods) | Area charts with many stacked series |
| Comparing categories | Horizontal bar, sorted largest first | Vertical bars with slanted labels, pie |
| Part of a whole, one total | Single stacked bar, or a sorted bar of shares | Pie or donut, unless 2–3 parts |
| Part of a whole, over time | Stacked bar (≤5 parts) or 100% stacked bar | Stacked area with many parts |
| Distribution | Histogram | Box plots for a general audience |
| Two measures, one relationship | Scatter plot | Dual-axis charts |
| Progress to a target | KPI tile with "of target" line, or bar with a target line | Gauges, dials, progress rings |
| One exact value | KPI tile | A chart with one bar |

If the brief asks for a type the table says not to use, say why in one sentence and offer the alternative. If the user still wants it, use it.

## Style

- Chart.js defaults are not the house style. Apply the shared options from `js/charts.js` to every chart.
- Bars start at zero. Line charts may start above zero, if the axis is labeled.
- At most 5 series in one chart. Group the rest as "Other", or split into small charts.
- Label series directly (at the line end, or a short legend above the chart). Hide the legend when there's one series.
- Light gridlines on the value axis only (horizontal lines for column and line charts, vertical for horizontal bars). No chart border, no background color.
- Axis labels muted 12px, formatted with `js/format.js`. Show 4–6 ticks. Don't rotate labels: use horizontal bars or shorter labels.
- Tooltips show the formatted value and the period or category. Nothing else.
- No 3D, no shadows, no gradient fills, no data labels on every point (label only the latest or the max if useful).
- Highlight, don't decorate: when one series or bar is the point, give it the accent and make the others gray (`--series-muted`). Only highlight a bar that really stands out from the rest (for example, more than about 10% away from the next one). When the values are close, color all bars the same and say "little difference" in the subtitle.
- Charts fill their panel's width and height, with a minimum height of 260px (320px for the main chart), so panels in a row line up.
- Don't plot a period that isn't over yet next to complete ones (this week, this month): it reads as a sudden drop. Leave it out and say "complete weeks" in the subtitle, or mark it clearly as partial.
- A chart that compares categories (brands, regions, channels) can't sit under a filter that picks one of those categories. See "Pages and filters" in design-system.md.
