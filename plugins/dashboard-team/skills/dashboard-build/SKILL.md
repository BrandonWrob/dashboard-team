---
name: dashboard-build
description: Build or change a dashboard from an approved BRIEF.md, using the team's design system, chart rules and code standards. Use only after the user has approved the brief, or for fixes to items already in it.
allowed-tools: Read(${CLAUDE_PLUGIN_ROOT}/**) Bash(bash ${CLAUDE_SKILL_DIR}/scripts/new-dashboard.sh *)
---

# Dashboard build

Build exactly what BRIEF.md lists, in the house style, with code a non-author can maintain.

## Before writing code

1. Read `BRIEF.md`. If it's missing or not `Status: approved`, stop and go back to the brief.
2. Read `${CLAUDE_PLUGIN_ROOT}/ORG-STANDARDS.md`.
3. Read the references with the Read tool. All three are short and you need all of them:
   - `${CLAUDE_SKILL_DIR}/references/design-system.md`: layout, type, color, components, states
   - `${CLAUDE_SKILL_DIR}/references/charts.md`: picking and styling charts
   - `${CLAUDE_SKILL_DIR}/references/code-standards.md`: file structure and code rules
4. Look at the data. Check the columns the brief relies on actually exist and parse (dates, numbers, blanks).

## New dashboard

1. Copy the starter by running exactly `bash ${CLAUDE_SKILL_DIR}/scripts/new-dashboard.sh <dashboard folder>` as its own command (not chained with other commands). It never overwrites files. Don't redesign the starter's styles. Fill it in.
2. Put brand values from ORG-STANDARDS.md into `styles/tokens.css` (accent, series colors, font). Change only token values, not token names.
3. Data: move the raw export into `raw/` (the starter's `.gitignore` keeps it out of git, and it is never published). Adapt `scripts/build_data.py` to it: `COLUMNS` lists only what the brief's items need, `clean()` handles what the profile found, and for people data it aggregates and hides groups under 5. Run it to write `data/dashboard.json`, and keep its "dropped" counts: the header shows the ones a user should know about. Set `IS_SAMPLE` to match.
4. Build each brief item as its own panel, with `data-brief="<ID>"` on the panel element. One item, one panel, one render function.
5. Delete starter panels and code you didn't use (including `.page-nav` styles on a one-page dashboard). Nothing from the starter stays unless an item uses it.
6. If the brief lists more than one page: `index.html` is the first page. Copy it to `<page>.html` for each other page (lowercase, hyphenated). Every page keeps the same header and adds the `.page-nav` links (styles are in `app.css`), and has only its own panels and filters. `main.js` already renders only the panels that are on the current page.
7. Give every filter a `name` attribute (`<select name="brand">`). The starter keeps it in the URL, so the review can open each value.
8. Write the dashboard's `README.md` from the starter's: how to open it, how to update the data, and one line for each item ID.

If the project already uses another stack (React, Streamlit, etc.), follow it instead of the starter. The design system, chart rules and the `data-brief` traceability still apply: in a framework, put `data-brief` on each panel's root element.

## Changes to an existing dashboard

Read the files you're changing first. Keep the existing structure and naming. Change only what the request needs. Don't reformat, rename or "tidy" unrelated code.

## Filters must fit the whole page

Before wiring a filter, try each of its values against every panel on the page. If a panel would ignore it, go blank, or stop answering its question, don't paper over it with a subtitle note or a hidden special case: stop and tell the lead it's a brief problem (the panel needs another page, or the filter goes).

## What never gets built unless the brief lists it

Export or download buttons, dark mode toggles, settings panels, search boxes, notification bells, user avatars or login UI, side navigation, tabs, pages the brief doesn't list, "AI insights" or summary blurbs, animated counters, tooltips that only repeat the label, refresh buttons, sharing buttons, and any control that doesn't do anything yet.

Decoration counts too: no emoji, icons beside every label, gradients, glow, glass effects, illustrations, hero banners or marketing copy.

If one of these seems useful, add it to the brief's Later list and mention it to the user in one line.

## Finish

Go straight to the `dashboard-review` skill. It loads the page in a browser, takes screenshots and reports console errors, so don't start your own server to check. The build isn't done until review passes.
