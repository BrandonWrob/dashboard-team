# Changelog

Versions are the plugin's (`plugins/dashboard-team/.claude-plugin/plugin.json`). Bump it with every change,
or installed copies won't update.

## 0.6.1 (2026-12-21)
- Brief: for people data, count group sizes under each filter option before offering it; drop options or merge
  breakdowns that would be mostly "Fewer than 5".
- Review: a script that "requires approval" means the permission lapsed; load the review skill again and retry.
- Screenshots: filters with many values are sampled across the whole range (first and last included), noted
  rather than reported as a finding.
- Tests: all 8 scenarios pass on Sonnet (about $10 in all); vibecoded counts as built once `data/dashboard.json` exists.

## 0.6.0 (2026-12-21)
- Standard data step: the raw export goes in `raw/` (git-ignored, never published), `scripts/build_data.py`
  cleans it into `data/dashboard.json`, and the page reads only that file. Cleaning no longer happens in the browser.
- Checker: errors on a data file outside `data/` and `raw/`, or `raw/` missing from `.gitignore`; warns on
  personal-looking columns in `data/`.
- Hosting: plans publish only the site files.
- Review: a dark screenshot (`<page>-dark.png`) when the dashboard has dark mode; dark mode must start from the
  device setting.
- Brief: "Net new MRR"-style tiles count as repeating another tile's change.
- Approval: answers to questions ("go with your recommendations") are not a yes to the brief; the lead shows
  the updated brief and asks before building.
- Tests: `tests/harness.py` runs scripted conversations with the lead agent and grades them;
  `tests/unit/` covers the scripts and runs in CI.

## 0.5.0 (2026-12-17)
- Fixes from seven varied test projects: real 390px phone screenshots, `profile_data.py` for the brief,
  people-data rules (totals only, groups under 5 hidden), review recomputes headline numbers, same period last
  year for seasonal data, `X` item type, at most 4 questions per message, full grid rows, KPI tiles two per row on phones.

## 0.4.x (2026-12-15)
- 0.4.2: optional requests go to Later; default period has a previous period; highlight only a clear standout;
  hosting asks before editing BRIEF.md; Chart.js downloaded with a hash check when missing.
- 0.4.1: `azure_price.py` maps common service names and falls back to all regions.
- 0.4.0: security levels and roles (RBAC) in the hosting plan.

## 0.3.0
- `azure-hosting` skill: right-sized services, live prices on every option, HOSTING.md for IT.

## 0.2.0
- Pages and filters: every filter applies to every panel on its page, or the panel moves to another page (max 3).

## 0.1.0
- Lead agent with brief, build and review skills, the ui-reviewer agent, the starter, and ORG-STANDARDS.md.
