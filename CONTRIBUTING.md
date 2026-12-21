# Changing the plugin

The plugin is mostly instructions (Markdown) plus a few small scripts. A one-line change to a skill can change
every dashboard the team makes, so test changes the same way every time.

## Where things live

| To change | Edit |
|---|---|
| Brand, stack, scope limits for the whole org | `plugins/dashboard-team/ORG-STANDARDS.md` |
| How the lead talks and its hard rules | `plugins/dashboard-team/agents/lead.md` |
| Interview and scope | `skills/dashboard-brief/SKILL.md` |
| Look and layout | `skills/dashboard-build/references/design-system.md`, `charts.md` |
| Code structure | `skills/dashboard-build/references/code-standards.md` and `assets/starter/` |
| What fails a build | `skills/dashboard-review/scripts/check_dashboard.py` |
| Hosting advice | `skills/azure-hosting/` |

Write instructions as rules with a reason ("Bars start at zero, or small differences look big"), not as long
explanations. Keep each SKILL.md short: the agent reads all of it every time.

## Workflow

1. Make the change on a branch.
2. Run the fast tests: `python3 -m unittest discover tests/unit` (seconds, free; CI runs them too).
3. If you changed instructions, run the scenarios they affect: `python3 tests/harness.py <scenario>`
   (see `tests/README.md`; about $0.10 for a brief-only scenario, $1-3 for a full build).
   Read the report, and look at the screenshots in `.runs/<time>/<scenario>/work/.review/`.
4. Bump the version in `plugins/dashboard-team/.claude-plugin/plugin.json` and add a CHANGELOG line.
5. Open a pull request with the scenario report pasted in.

When a real dashboard goes wrong, add a scenario that reproduces it (a dataset in `tests/make_data.py` and a
`tests/scenarios/<name>.json`) before fixing it, so it stays fixed.
