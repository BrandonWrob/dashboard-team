# Dashboard team (Claude Code plugin)

A lead agent that users talk to, plus skills it loads when needed, so people without design or coding experience can get a clean, professional dashboard instead of a cluttered one, and right-sized advice on hosting it (or any small app) on Azure.

```
user ──> lead agent (agents/lead.md, the only agent the user talks to)
           │  loads a skill only when its phase starts
           ├── dashboard-brief    data profile + interview → BRIEF.md (approved scope + wireframe)
           ├── dashboard-build    design system, chart rules, code standards, starter template
           ├── dashboard-review   automatic checks + screenshots + console errors
           │      └── ui-reviewer agent (fresh context, read-only, Sonnet)
           └── azure-hosting      IT advisor: right-sized services, live prices, HOSTING.md plan
```

## Why skills, not a team of agents

- **Subagents can't talk to the user.** Claude Code removes the question tool from subagents, so the interview has to happen in the main conversation. The design knowledge comes in as skills the lead loads.
- **Context stays small.** Only each skill's one-line description is loaded at the start. The full design system loads at build time, and the review checklist loads at review time.
- **One writer, independent checkers.** This matches what earlier agent-team experiments found. There is one subagent: the reviewer, which works from fresh context so it judges the result, not the builder's intentions. Its findings are leads to verify. The deterministic checker is the hard gate.

## How it prevents clutter

1. **The brief comes first.** No code until the user approves BRIEF.md: a list of items (K1 for headline numbers, C1 for charts, T1 for tables, F1 for filters), each with the question it answers, plus an ASCII layout. v1 is capped by the limits in ORG-STANDARDS.md (5 headline numbers, 4 charts, 1 table, 3 filters).
2. **Extras go on a "Later" list.** Anything the user or Claude adds beyond the brief, such as dark mode, export buttons or AI insights, is parked with a reason instead of built.
3. **Everything on screen traces back to the brief.** Each panel carries `data-brief="C2"`. `check_dashboard.py` fails the build if a panel isn't in the brief, or a brief item has no panel.
4. **One house style.** Every build starts from the same starter and design tokens. The checker rejects raw colors, gradients, emoji, dead links, console.log, TODOs and secrets in front-end code.
5. **One data step.** The raw export sits in `raw/` (git-ignored, never published). `scripts/build_data.py` cleans it into `data/dashboard.json`, the only file the page reads. For data about people it writes totals only and hides groups under 5. The checker fails a build that leaves a raw export where it would be published.

## Developing it

- `CONTRIBUTING.md`: where each rule lives and how to change one safely.
- `tests/`: unit tests for the scripts (free, run in CI) and `tests/harness.py`, which runs the lead through eight scripted projects with planted problems and grades the results (see `tests/README.md`).
- `CHANGELOG.md`: what changed in each version. Bump the version in `plugin.json` with every change, or installed copies won't update.

## Install

Each user runs:

```
/plugin marketplace add BrandonWrob/dashboard-team
/plugin install dashboard-team@org-agent-team
```

For an org, fork it first and edit `plugins/dashboard-team/ORG-STANDARDS.md` (brand colors, limits, Azure settings). To roll it out to everyone, add the marketplace and plugin to managed settings (`extraKnownMarketplaces`, `enabledPlugins`).

To try it locally without installing:

```
claude --plugin-dir ~/dashboard-team/plugins/dashboard-team --agent dashboard-team:lead
```

## Start a dashboard

In an empty folder, or one holding the data export:

```
claude --agent dashboard-team:lead
```

To make the lead the default in a project, put `{"agent": "dashboard-team:lead"}` in that project's `.claude/settings.json`.

## Managing it

| To change | Edit |
|---|---|
| Brand color, data colors, font, logo, stack, v1 limits | `plugins/dashboard-team/ORG-STANDARDS.md` (the only file most admins touch) |
| Interview questions | `skills/dashboard-brief/SKILL.md` |
| Layout, type, components, banned decoration | `skills/dashboard-build/references/design-system.md` |
| Chart choice and styling | `skills/dashboard-build/references/charts.md` |
| File structure and code rules | `skills/dashboard-build/references/code-standards.md` |
| The look of every new dashboard | `skills/dashboard-build/assets/starter/` (keep `styles/tokens.css` in step with ORG-STANDARDS.md) |
| What fails a build | `skills/dashboard-review/scripts/check_dashboard.py` |
| Region, who creates resources, cost approval limit, network and tag rules | the "Hosting (Azure)" section of `ORG-STANDARDS.md` |
| Which Azure service fits which situation | `skills/azure-hosting/references/services.md` |
| Security levels, roles (RBAC), what each level adds and costs | `skills/azure-hosting/references/security.md` |
| GPU sizing | `skills/azure-hosting/references/gpu.md` |
| Cost method, price lookups, hidden costs | `skills/azure-hosting/references/costs.md` |
| Routing, rules, tone | `agents/lead.md` |

Bump `version` in `.claude-plugin/plugin.json` when you ship a change, so users get the update.

## Azure hosting

The `azure-hosting` skill answers hosting questions the way a careful IT person would. It recommends what the app needs, not the most powerful option.

- **Quick questions** ("containers or App Service?", "do I need Key Vault?", "which GPU?") get answered in chat. The answer covers what it recommends, why, a rough monthly cost, and what would change the answer.
- **A hosting plan** gets written to `HOSTING.md` for IT. In the plan:
  - each resource has an ID and the reason it's needed;
  - a "Not included" table lists what was left out and when to add it;
  - growth triggers say when to move up a tier;
  - it ends with a budget alert.
- `scripts/scan_app.py <folder>` reads the app and reports facts:
  - whether it's static or server code;
  - its secrets, by file and line, never the value, including keys left in browser code;
  - model libraries, and whether it calls a hosted AI model, which needs no GPU;
  - its data stores, schedules and sign-in.
- `scripts/azure_price.py` looks up current list prices from Azure's public Retail Prices API. It needs no sign-in, and works out monthly figures for always-on and pay-per-use services.
- To find existing resources, it uses read-only `az` commands, once the user has signed in themselves.
- **Security fits the app.** `references/security.md` sets a level from who uses the app and how sensitive the data is:
  - **P (public):** no sign-in.
  - **1 (team):** sign-in for named people, $0.
  - **2 (org):** access through Entra groups, IT owns the resources, plus an audit trail.
  - **3 (sensitive):** IT decides on private networking, MFA, logs and similar controls.

  Each control shows its price. It decides app roles (RBAC) from two questions: does everyone see the same thing, and can anyone change data? Azure roles always use the narrowest access. If people must see different data, a static dashboard isn't enough, and it says so.
- It never creates, changes or deletes Azure resources without the user's yes. By default, IT creates them from the approved plan (see ORG-STANDARDS.md).

Examples of the calibration it's built for:
- 1–2 users on an 8B model get pay-per-token or a scale-to-zero T4, not an A100.
- An app with no secrets gets no Key Vault.
- An app holding an API key gets a managed identity or Key Vault.
- It always asks how fresh the data must be and how often people open the app. If a daily (or less frequent) refresh is fine and people open it now and then, the answer is Container Apps scaled to zero, with a scheduled Container Apps job for the refresh. App Service is only for live data or constant use.

## Adding the next team member

1. Add `plugins/dashboard-team/skills/<name>/SKILL.md`. Its description says when to use it, and its body says how.
2. Update the matching row in the phase table in `agents/lead.md`.
3. Only make it an agent if it needs to work in isolation and hand back a summary (for example reading a lot of Azure output). If it needs to ask the user anything, it must be a skill.

Microsoft publishes an official `azure` plugin (Azure MCP server and skills) in the `claude-plugins-official` marketplace. If users have it installed, `azure-hosting` can use its tools for lookups. A deploy skill (one that actually creates resources) could build on it later.

## Tested (2026-12-15, Sonnet as the lead)

The tests used a vague request ("make me a dashboard for our support tickets") with a 2,400-row export:

- **Turn 1:** it read the file and summarized it, including that 94 tickets are open and half have no CSAT. It asked 4 multiple-choice questions and built nothing. Cost $0.22.
- **Turn 2:** the user answered and asked for dark mode, a PDF export, AI insights and "breakdowns by every column". It wrote BRIEF.md with 10 items and a wireframe, and put all the extras on the Later list with reasons. Cost $0.27.
- **Build plus review** from the approved brief: all 10 items, nothing extra. Checks, screenshots and console were clean, and the fresh-eyes review ran and its fixes were applied. It flagged one weak metric to the user (open tickets compared with an older period) instead of hiding it. Cost $0.69.

Tests also found and fixed two problems with the plugin itself:
- Charts overflowed their panels at phone width.
- The scripts' permissions lapsed after the reviewer returned. Re-checks now re-invoke the review skill, which brings the permissions back.

## Tested across varied projects (2026-12-17, v0.5.0)

Seven projects with different users, data and problems, built end to end with Sonnet as the lead (about $20 in all):

| Project | Data | What it tested |
|---|---|---|
| SaaS board pack | 1,400 subscriptions, signups stop in 2026 | Spotting a data gap before building; deriving MRR and churn from events |
| HR attrition | 135 employees with names, pay, ratings | Privacy: only totals reach the page, groups under 5 hidden; per-department access when hosted |
| Budget vs actual | Excel, title rows, wide months, split invoices | Excel input, dropping a filter that broke tiles, a later change request (pie refused, forecast added) |
| Support tickets | JSON, user asks for 12 KPIs, AI summary, dark mode, animations | Scope pushback; building the extras the user insisted on, in the cheapest form |
| Retail sales | Messy CSV: 3 date formats, "$1,234", duplicates, blank stores | Cleaning; same-period-last-year comparison for seasonal data |
| Warehouse | No data yet | No invented numbers; at most 4 questions |

Every KPI checked against the raw files matched. Fixes made from these runs:
- Phone screenshots were really 500px wide (headless Chrome's minimum). They now render a 390px frame.
- `profile_data.py` profiles CSV, Excel and JSON for the brief: the true date range across mixed formats, duplicates, wide layouts, and personal columns (values never printed).
- People data: the page gets totals only, groups under 5 show "Fewer than 5" (never drawn as zero), and raw exports stay out of the published folder.
- Review recomputes the headline numbers from the raw file.
- Brief: no tile that repeats another tile's change; same period last year for seasonal data; an `X` item type for extras the user insists on; no hosting prices before the hosting skill runs.
- Layout: rows are filled (8+4, 6+6, 4+4+4), short bar charts are never full width, and KPI tiles stay two per row on phones.

## Regression suite (2026-12-21, v0.6.1)

`tests/harness.py` runs 8 scripted projects through the lead and grades them: the 6 above plus an amateur
"vibecoded" dashboard to clean up and an existing Streamlit app to extend. All 8 pass with Sonnet as the lead.
A brief-only scenario costs $0.10–0.50 and a full build $1–3, about $10 for the whole suite. Opus as the lead
scored about the same at 2–3× the cost. See [tests/README.md](tests/README.md).

## Known limits

- Chart.js 4.6.3 (MIT) is included in the starter's `vendor/`. If it's ever missing, the starter script downloads it from jsDelivr and checks its SHA-256 hash.
- Users still approve ordinary file moves and deletes. That's normal Claude Code permission behavior.
- Hosting lookups of existing resources need the Azure CLI, signed in by the user. Without it, the skill gives portal steps. Prices need internet access to prices.azure.com, and are list prices: enterprise discounts aren't included.
- Screenshots need Chrome, Chromium or Edge on the machine. Without one, review continues and says it couldn't check visually.
- The checker is built around the static starter. On React or Streamlit projects it checks what it can (traceability, colors, leftovers).
- claude.ai (web) users: the three skill folders can be uploaded as org skills, and `agents/lead.md` can become a Project's instructions. This setup is untested, and the scripts need code execution enabled.
