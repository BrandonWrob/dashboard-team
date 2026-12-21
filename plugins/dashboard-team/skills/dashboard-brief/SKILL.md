---
name: dashboard-brief
description: Interview the user and write BRIEF.md, the approved scope for a dashboard, before any code is written. Use at the start of every new dashboard, and whenever the user asks to add a panel, page, chart, filter or feature to an existing one.
allowed-tools: Read(${CLAUDE_PLUGIN_ROOT}/**) Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/profile_data.py *)
---

# Dashboard brief

The brief is the contract for the build. It decides what gets built and, just as important, what doesn't. A good brief takes 2–3 short rounds of questions. It ends with the user approving a written scope and a rough layout.

Read `${CLAUDE_PLUGIN_ROOT}/ORG-STANDARDS.md` first for the scope limits and brand.

## 1. Look before you ask

Check what's already there, so you don't ask what you can find out:
- An existing BRIEF.md: this is a change request. Skip to step 5.
- Data files (CSV, Excel, JSON) in the folder, or one the user attached: profile each one with `python3 ${CLAUDE_SKILL_DIR}/scripts/profile_data.py <file> [<file>...]`, run as its own command. It reads every date format, so trust its date range over a quick look at the first and last rows. Mention what you found in your first message: row count, date range, and anything messy (blanks, mixed formats, duplicates, columns that look personal). Don't paste the values of personal columns into the chat.
- No data yet: don't wait for it, and don't make it up. Ask for the column names (or a sample of a few rows) and build later with a labelled sample file.
- An existing app or framework in the folder: note it. The build follows it.

## 2. Ask in rounds

At most 4 questions per message, and at most 3 rounds. If you have more, ask the 4 whose answers change the most now, and fill the rest with defaults you state in the brief, where the user can change them. Use the AskUserQuestion tool if you have it; otherwise ask in plain text and wait. Give a recommended option for every question where one is sensible. Skip anything you already know.

**Round 1: purpose** (always ask)
- Who looks at it, and what do they decide or do with it? ("The ops managers, every Monday, to decide where to move staff.")
- What are the 3–5 numbers they'd want to see first?
- Where does the data come from, and how often does it change? (File export, database, spreadsheet, API. Daily, weekly, live.)
- Is there anything sensitive in it (names, salaries, customer details)?

**Round 2: content** (ask what round 1 left open)
- What should each headline number be compared with? (Last period, target, same period last year, nothing.)
- How should things be broken down? (By region, team, product, month...)
- Which filters do they really use? Suggest 0–2. Date range is the usual one.
- Do they need to see individual rows (a detail table), or only totals?

**Round 3: look and fit** (only if needed)
- Any brand or look to match? (Otherwise the org standard is used; say so.)
- Mostly on a laptop, a big screen on a wall, or phones?

Stop asking once you can fill in the brief. Never ask about things the build decides (colors, fonts, chart library, spacing).

## 3. Turn answers into a scope

Map each thing the user wants onto one item with an ID:
- `K1, K2...` headline numbers (KPI tiles)
- `C1, C2...` charts
- `T1` table
- `F1, F2...` filters
- `X1, X2...` anything else the user asked for and kept after you explained the cost (a written summary, a theme toggle). Rare: most dashboards have none.

For each item, write the question it answers. If you can't say what question an item answers, it doesn't go in.

Each tile shows a different number. A tile that is another tile's change repeats it, even under another name: "MRR growth %" or "Net new MRR" next to "MRR ▲2.2% vs last month" is the same fact twice. Drop it and pick another number, or leave the slot empty.

For each KPI with a comparison, check the comparison is fair:
- A flow (tickets created, revenue, orders) compares with the same-length previous period. Pick a default date range that has a previous period in the data (for example the last 13 weeks, not "all"), so the tiles show their comparison on first load.
- If the data covers more than a year and the business is seasonal (retail, travel, tax, education), recommend comparing with the same period last year instead. Otherwise November looks like a big win over August every year.
- A snapshot (open right now, backlog, current headcount) can't be compared with a past period unless the data has past snapshots. Without them, compare with a target or show no comparison.
- A rate or average (median resolve time, CSAT) needs enough data in both periods. Note the count it's based on.

Then check every filter against every panel. For each filter value (including "All"), ask: does every panel on the page still answer its question? A panel fails if it would ignore the filter, go empty, shrink to one bar or line, or compare things the filter has narrowed to one. When a panel fails:
- Put it on its own page with the filters that suit it (for example, an overview page that compares brands with no brand filter, and a brand page with one), or
- Drop the filter, or move the panel to Later.

Pick the option that fits how they'll use it, and explain it in one sentence when you show the brief. Most dashboards stay one page. Never leave a panel with a note saying a filter doesn't apply.

**Data about people** (staff, patients, students, customers by name) needs two more rules, whatever the user's role. Write both into the brief:
- The page gets counts, not people. A data step turns the raw export into totals per group and period. No names, IDs, pay or per-person rows (even without names, one row per person can be re-identified) reach the browser.
- Small groups are hidden, not just marked. Any number or breakdown that covers fewer than 5 people shows "Fewer than 5" instead. A reason for leaving, a rating or pay in a group of 2 points at one person. Say this in one line when you show the brief, and name the groups it will affect.
- Count before you offer. For every breakdown, check group sizes in the data under each filter option you plan to offer (a python3 one-off is fine). If an option would hide most of a breakdown's groups (for example, 8 leavers in 12 months spread over 6 departments), don't offer that option, or drop or merge that breakdown (department into division, months into quarters). Tell the user why in one line.

Choose chart types with the rules in `${CLAUDE_PLUGIN_ROOT}/skills/dashboard-build/references/charts.md`.

Stay within the scope limits in ORG-STANDARDS.md. A request worded as optional ("would be cool", "maybe", "nice to have") goes in Later unless it answers the dashboard's main question. Say so in one line, and offer to move it in if they want it. If the user asked for more, rank by how often they'll use it. The rest goes in **Later**, with a one-line reason. Also put in Later anything you were tempted to add that the user didn't ask for. Typical examples: export buttons, dark mode, drill-downs, alerts, user settings, extra pages for more content (pages exist to give panels the right filters, not to fit more in).

## 4. Write BRIEF.md and get approval

Copy `${CLAUDE_SKILL_DIR}/assets/BRIEF.template.md` to `BRIEF.md` in the dashboard folder and fill it in. Include an ASCII wireframe for each page, with its filters drawn in: it's the fastest way for the user to catch a wrong layout.

Then show the user a short version: the item list, the wireframe and the Later list. Ask: "Does this look right? Anything to add, drop or move?" Don't build until they say yes to this short version. Answers to your questions are not that yes, even "go with your recommendations" or "use the defaults": update BRIEF.md, show the short version again and ask. If they change something, update BRIEF.md and confirm again. Set `Status: approved` and today's date once they agree.

## 5. Change requests on an approved brief

1. Read BRIEF.md.
2. If the request is already a listed item or a fix to one, no brief change is needed. Go back to the lead.
3. Otherwise add it as a new item (or move it from Later), with the question it answers. If it pushes past a scope limit, tell the user what it will crowd and offer a swap.
4. Show the change in one or two lines, get a yes, and add a line to the brief's change log.
