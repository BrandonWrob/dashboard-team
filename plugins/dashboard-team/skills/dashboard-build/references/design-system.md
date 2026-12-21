# Design system

A dashboard is a tool someone reads in under a minute. The design is right when the most important number is found first, every number is easy to trust, and nothing on the page competes with the data.

All values below exist as tokens in the starter's `styles/tokens.css`. Use the tokens. Never type a raw color, font or size into component CSS or JavaScript.

## Layout

- One page, unless the brief lists pages (see "Pages and filters"). Content max width 1440px, centered, 24px page padding (16px under 640px).
- 12-column grid, 16px gaps. Panels span 3, 4, 6, 8 or 12 columns.
- Reading order, top to bottom:
  1. **Header**: title, a one-line subtitle (who it's for or what it covers), the data's "as of" time, and filters on the right.
  2. **KPI row**: 3–5 tiles of equal width.
  3. **Main chart**: the brief's most important chart, 8 or 12 columns wide.
  4. **Supporting charts**: 4 or 6 columns each.
  5. **Detail table**, if any, full width at the bottom.
- Align panels to the grid. Panels in a row have the same height.
- Fill every row: 8+4, 6+6, 4+4+4 or 12. With 3 charts, make the main one 12 wide and the other two 6+6. A bar chart with 5 bars or fewer is never 12 wide: it looks empty.
- Whitespace separates groups. Don't add dividers, extra borders or section backgrounds to do that job.
- Under 960px, panels stack to one column in reading order. KPI tiles stay two per row, even on a phone.

Dark mode is not built unless the brief lists it. When it does, it starts from the device setting (`prefers-color-scheme`), with any toggle only overriding it: dark colors are a second set of token values, never separate CSS. The review then screenshots it.

## Type

- One font family (the token `--font-sans`). Weights 400 and 600 only.
- Size scale: 12, 13, 14, 16, 20, 28px. Body and table text 14px. Panel titles 14px/600. Page title 20px/600. KPI values 28px/600.
- All numbers use `font-variant-numeric: tabular-nums` so digits line up.
- Sentence case everywhere ("Tickets closed", not "Tickets Closed" or "TICKETS CLOSED"). The one exception is short table headers, which may be uppercase 12px.
- Labels say what the number is and its unit or period: "Revenue, last 30 days", not "Revenue".

## Color

- The page is neutral: white panels on a very light gray background, dark gray text, light gray borders.
- Color is for data. The accent color appears on the main series, on focus outlines, and on the active filter. Nowhere else.
- Series colors come from the categorical palette, in order. Use as few as possible. One series gets the accent. Don't color bars by category when the category is already on the axis.
- Good and bad colors only for status that has a direction (above or below target). Always pair them with an arrow or sign (▲ 4.2%, ▼ 1.1%). Never use color alone.
- Text contrast at least 4.5:1. Muted text uses `--text-muted`, which passes on both backgrounds.

## Components

**Panel**: white, 1px border, 8px radius, 16px padding, no shadow. Title top-left (14px/600). Optional subtitle below it in muted 13px (unit, period, or how it's calculated). Optional footnote at the bottom in muted 12px (source, caveats).

**KPI tile**: a panel containing the label, the value, and a comparison line.
- Value: formatted short (1.2M, 84.3%, $45.2K), 28px.
- Comparison: arrow, change, and what it's compared with, all in one line: "▲ 4.2% vs last month". If the brief gives no comparison, leave the line out. Don't invent one.
- Whether up is good depends on the metric (more tickets = bad). The brief or the metric decides the color, not the direction.
- A sparkline only if the brief asks for one.

**Chart panel**: title and subtitle, then the chart, filling the panel. See charts.md.

**Table**:
- Text left-aligned, numbers right-aligned with tabular figures, same decimals in a column.
- Header row muted, 12px, with a bottom border. Row borders 1px light gray. No zebra stripes, no vertical lines.
- At most 25 rows shown. Say so if there are more ("Showing 25 of 1,240"). Sort by the column the brief names.
- Sticky header if the table scrolls.

**Filters**: native `<select>` or date inputs styled with tokens, in the header, each with a visible label and a `name`. See "Pages and filters" for which panels a filter may sit above.

## Pages and filters

Everything on a page must be relevant under every filter setting. A filter is a promise that the whole page responds to it.

- **A filter applies to every panel on its page.** No panel ignores it, and no subtitle says "this filter doesn't apply". If a panel can't follow a filter, the panel is on the wrong page.
- **Every panel still answers its question for every filter value.** Try each value in your head: a chart comparing brands is meaningless with one brand selected; a "by region" chart is a single bar when one region is selected; a 26-week trend can't follow a "last 4 weeks" filter. Each of these is a page problem, not a rendering detail.
- **When panels need different filters, split them into pages.** Typical split: an overview page that compares things side by side (no filter on the thing being compared), and a detail page with a filter to pick one of them. Other fixes: drop the filter, or drop the panel to Later. The brief decides which; the build never improvises one.
- **Pages:** at most 3. Each page has its own one-line purpose, its own filters, and follows the same reading order (KPIs, main chart, supporting charts, table). A panel appears on one page only.
- **Navigation:** a row of plain text links under the page title (`.page-nav`), one per page, the current one marked with `aria-current="page"`. No sidebars, icons, tabs that hide content on the same page, or breadcrumbs.
- **Filter values live in the URL** (`?brand=Cardivex`), so a link reopens the same view and the review can open every value. The starter does this for every `<select name>`.

## States

Every panel handles four states. They aren't extras: they're how users know a number can be trusted.
- **Loading**: a muted "Loading…" line, or a light gray block the panel's size. No spinners.
- **Empty**: "No data for this filter" in muted text, centered.
- **Error**: "Couldn't load <what>." plus a short reason, in muted text. Log the details to the console. Don't show a stack trace.
- **Stale or sample**: if the data is older than the brief's refresh period, or is sample data, say so in the header next to the "as of" time.
- **Hidden (small group)**: when the brief hides groups of fewer than 5 people, a hidden value shows as "Fewer than 5", in place: in the tile, beside the bar's label, or as a gap in a line. Never draw it as a zero-height bar or a zero point: on a chart, a hidden value that looks like 0 is a wrong number.

## Numbers

- Use `js/format.js` for every number shown. Don't format inline.
- Abbreviate large numbers in KPI tiles and on axes (12.4K, 3.1M). Show them in full in tables (12,431).
- Percentages: one decimal (84.3%). Currency: symbol and short form in tiles ($45.2K), full in tables ($45,210).
- Dates: "Dec 15, 2026" in text, "Dec 15" or "Dec" on axes (or the org's locale order). Say the time zone if it matters.
- Zero is shown as 0, missing as an en dash (–), never as blank or NaN.

## Accessibility

- Every chart has an `aria-label` that states its main point ("Tickets per week, rising from 120 to 180 since October").
- All controls work with a keyboard and show the focus outline.
- Respect `prefers-reduced-motion`: no chart animation then. Keep animation short (≤300ms) otherwise.

## Things that read as low quality

Avoid all of these, even when they seem to add polish:
- Gradients, glows, glass effects, heavy shadows, rounded corners above 8px.
- Emoji or icons used as decoration, or an icon beside every label.
- More than one accent color, rainbow-colored bars, a different color for every KPI tile.
- Centered body text, ALL CAPS titles, mixed fonts.
- Vague labels ("Overview", "Metrics", "Insights") and marketing copy ("Unlock your data's potential").
- Fake precision (84.2817%), or numbers without units or periods.
- Buttons and links that don't do anything, or placeholder sections ("Coming soon").
- Panels added to fill space.
- A filter that some panels ignore, or a panel that goes blank, shows a single bar or stops making sense for some filter value.
