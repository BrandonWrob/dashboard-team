---
name: dashboard-review
description: Check a dashboard before calling it done. Runs the automatic checks (scope traced to BRIEF.md, design tokens, leftovers), takes screenshots, and gets a fresh-eyes review from the ui-reviewer agent. Use after every build or change, and whenever the user asks if the dashboard is ready.
allowed-tools: Read(${CLAUDE_PLUGIN_ROOT}/**) Bash(python3 ${CLAUDE_SKILL_DIR}/scripts/check_dashboard.py *) Bash(bash ${CLAUDE_SKILL_DIR}/scripts/screenshot.sh *)
---

# Dashboard review

Two kinds of check, in this order. The automatic checks are the hard gate. The reviewer's comments are leads to verify, not orders.

## 1. Automatic checks (must pass)

```
python3 ${CLAUDE_SKILL_DIR}/scripts/check_dashboard.py <dashboard folder>
```

Fix every ERROR. For each WARN, either fix it or be able to say in one line why it's fine. Re-run until there are 0 errors. Never get a check to pass by editing BRIEF.md behind the user's back, or by renaming things to dodge a pattern. If the brief really needs to change, that's a brief change: ask the user.

Then check the numbers. For the default view, recompute every KPI tile and one chart value straight from the raw data file, with a short `python3` script you write now, without reading the dashboard's code. Compare with what the page shows (the screenshot or the dumped page). A mismatch is a bug until you can explain it in one line (for example, the period ends at midnight before the export date). If you can't run the script, tell the user the numbers weren't cross-checked.

## 2. Screenshots

```
bash ${CLAUDE_SKILL_DIR}/scripts/screenshot.sh <dashboard folder> <dashboard folder>/.review
```

It opens every page, then every value of every filter, the way a user would. It saves a screenshot of each (`<page>-desktop.png`, `<page>-phone.png`, `<page>--<filter>-<value>.png`, and `<page>-dark.png` when the dashboard has a dark mode) and prints findings: console errors, panels that are blank or show a "No data" or error message, charts cut to a single point, and filters that don't change the page.

Every finding needs a fix or a one-line reason. A console error is a bug. A panel that goes blank, empty or single-point under some filter value is usually not a code bug but a page problem: the panel doesn't belong under that filter. Don't hide it with a special case or a "doesn't apply" note. Tell the user and propose the fix from the brief skill (move the panel to its own page, or drop the filter), as a brief change.

Look at the images yourself too. Typical misses: overlapping or clipped labels, a chart that didn't render, a chart wider than its panel (especially on the phone image), rows of panels that don't line up, the phone view not stacking. If no browser is available, say so and continue. Add `.review/` to `.gitignore`.

## 3. Fresh-eyes review

Hand the review to the `ui-reviewer` agent (`dashboard-team:ui-reviewer`). Give it only paths, not your reasoning or a summary of what you built, so it judges the result and not your intentions:

> Review the dashboard in <absolute folder>. Brief: <folder>/BRIEF.md. Screenshots: the .png files in <folder>/.review/ (if any).

Skip this step for a small fix to one panel (a label, a color, a number format). Run it for a new dashboard and for any new or changed item.

## 4. Act on the findings

For each finding, check it against the code or the screenshot before you change anything. Fix what's real. Drop what isn't, and don't argue about it. If a finding asks for something outside the brief, it goes to the brief's Later list, not into the build.

Then check again: invoke this skill again and repeat steps 1 and 2 (skip step 3 unless you changed an item's content). Invoke the skill again rather than re-running the scripts from memory, because permission to run them comes with the skill. Run each script as its own command, exactly as written above, not chained with `;` or `&&`. If a script comes back with "requires approval", that means the permission lapsed: invoke this skill again and rerun it before you tell the user anything is blocked.

## 5. Tell the user

Keep it short:
- How to open it (the README command), in one line.
- Anything you couldn't check (no browser, no real data yet).
- Anything you decided they should know about (a data problem, an item you couldn't build as briefed). Not a list of everything that passed.
