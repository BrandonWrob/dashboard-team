# Code standards

The person who maintains this dashboard may not be the person who asked for it, and may not be a developer. Write code for them: plain, predictable, and small.

## File structure (static stack)

```
index.html          page structure; one <section> per brief item
<page>.html         one more file per extra page the brief lists (same header, styles and js/)
styles/tokens.css   every color, font, size and spacing value; nothing else
styles/app.css      layout and components; uses tokens only
js/main.js          starts the page: load data, read filters, render panels
js/data.js          loads data/dashboard.json and aggregates it for panels; no DOM code
js/panels.js        one render function per brief item, named after it (renderK1Revenue)
js/charts.js        shared chart options and helpers
js/format.js        all number, currency, percent and date formatting
raw/                the raw export, as delivered; in .gitignore, never published
scripts/build_data.py  turns the raw export into data/dashboard.json: keeps only the columns the page uses, cleans, dedupes
data/dashboard.json the only data file the page reads, with a meta block (as of, sample or real, rows dropped and why)
vendor/             third-party files, pinned versions (Chart.js 4.6.3)
README.md           how to open it, how to update the data, what each item shows
BRIEF.md            the approved scope
```

Keep each JS file under about 300 lines. If one grows past that, the dashboard probably has too much in it: check the brief before splitting files.

## Rules

- **No build step, no npm, no framework** unless the project already has one. ES modules loaded with `<script type="module">`. Chart.js is loaded from `vendor/`, not a CDN, so it works on locked-down networks.
- **Filters live in the URL.** Each filter is a `<select name="...">`. `main.js` reads its starting value from the query string and writes it back on change, as the starter does. Don't keep filter state anywhere else.
- **Pages are separate HTML files** linked with plain `<a href>` links. `main.js` renders only the panels whose element is on the current page. No client-side router.
- **Data is separate from display.** `data.js` returns plain arrays and objects. Panels receive data and render it. Panels never fetch.
- **Cleaning happens once, in `scripts/build_data.py`**, not in the browser: date formats, "$1,234" numbers, spelling variants, duplicates, columns the page doesn't use. The browser only filters and sums. When the data is about people, the script also aggregates to the groups the page shows and hides groups under 5, so no per-person row reaches `data/`.
- **One render function per brief item.** It takes the data and the current filters, and draws its own panel, including loading, empty and error states.
- **No hard-coded data in code.** Numbers come from `data/`. Constants such as targets go in one `CONFIG` object at the top of `main.js`, with a comment saying where the value comes from.
- **No raw values in styles.** Colors, fonts and sizes come from `tokens.css`. JS reads tokens through `getComputedStyle`, as the starter does. No inline `style=""` attributes, no `!important`.
- **Handle bad data.** Missing values, unparseable dates and empty files show as states, not crashes or NaN.
- **No leftovers.** No `console.log` (use `console.error` for real errors only), no commented-out code, no unused functions, CSS or files, no TODOs, no lorem ipsum.
- **Names say what things are**: `ticketsByWeek`, not `data2`. Comments explain why, not what, and are rare.
- **Security.** Never put secrets, keys, or connection strings in the front end. Insert data as text (`textContent`), never as HTML (`innerHTML`) when it came from a file or a user.
- **Accessibility.** Semantic elements (`header`, `main`, `section`, `table`, `label`). Charts get `role="img"` and an `aria-label`.

## When the project uses another stack

Follow that project's conventions, structure and tooling. Keep the same separation (data, panels, formatting, tokens), the one-render-per-item rule, and `data-brief` on each panel. Don't add a library the project doesn't already use without asking the user.
