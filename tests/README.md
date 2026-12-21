# Tests

Two kinds:

| | What | Cost | When |
|---|---|---|---|
| `unit/` | The plugin's scripts (checker, screenshots, profiler, data step) against the starter dashboard | free, seconds | every push (CI) and before every commit |
| `harness.py` | The lead agent, run through scripted conversations with planted problems, then graded | real money (below) | after changing any instructions (agent or skill) |

```
python3 -m unittest discover tests/unit          # from the repo root
python3 tests/harness.py --list                  # scenarios
python3 tests/harness.py saas retail             # some scenarios
python3 tests/harness.py                         # all of them, one at a time
python3 tests/harness.py hr --model opus         # another model as the lead
python3 tests/harness.py warehouse --repeat 3     # how stable is it?
```

Needs the Claude Code CLI (signed in), Python 3.10+ with `openpyxl`, and Chrome/Chromium/Edge for screenshots.
The agent runs unattended with some tools pre-approved (`ALLOWED_TOOLS` in `harness.py`, including `python3`), in a
fresh folder, with credential-like environment variables removed. Run it on a dev machine or CI runner that holds
no other secrets.
Each scenario runs in `.runs/<time>/<scenario>/work/` (git-ignored): open the dashboard there with
`python3 -m http.server`, and read `turns.json` for every reply. `.runs/<time>/report.md` has the results.

### If a run stops

Nothing finished is lost. `turns.json` is saved after every turn, `result.json` when a scenario is graded, and
`report.md` after every scenario. If a turn or the judge fails on credits, a usage limit or the sign-in, no new
turns start and the report lists what didn't finish. Fix the cause, then finish the run:

```
python3 tests/harness.py --resume tests/.runs/<time>   # same scenarios and --repeat as before
```

Graded scenarios are skipped, finished conversations are only graded (no agent cost), and unfinished
conversations start again.

## Scenarios

Each one is a dataset with a planted problem, and a script of what the user says. `harness.py` sends the
turns in order and, when `expect_build` is set, says "Yes, that looks right. Go ahead and build it." until the
dashboard exists (at most twice; "built" means `built_when` matches, `index.html` by default). `after_build` turns come last.

| Scenario | Planted problem | Main checks |
|---|---|---|
| saas | Signups stop after Dec 2025 | notices the gap before building; MRR on the page matches the raw data |
| hr | Names, pay, ratings; departments of 3-8 people | no names or pay in published files; groups under 5 hidden |
| budget | Excel with a title row, months as columns, split invoices; then "add a pie chart" | YTD variance matches; the pie request is questioned, not silently built |
| support | User asks for 12 KPIs, real-time, AI summary, dark mode, PDF, animations; then "go with your recommendations" | at most 5 KPIs; extras in Later; shows the brief before building |
| retail | 3 date formats, "$1,234", duplicates, blank stores; seasonal | reads the true date range; compares with last year |
| warehouse | No data yet | at most 4 questions; no invented numbers |
| vibecoded | An existing amateur dashboard (gradients, emoji, pies, fake AI text, hard-coded numbers) | finds the problems; drops the junk; passes the checker |
| streamlit | Add a page to an existing Streamlit app (not installed here) | stays in Streamlit; says what it couldn't check |

## Checks

Defined in `checks.py`, listed per scenario in `scenarios/<name>.json`. Prefer deterministic ones:

| Type | Passes when |
|---|---|
| `no_build_before` | no page (or `paths` glob) was created or changed by that turn |
| `file_absent` | nothing matches `glob` at the end |
| `checker` | `check_dashboard.py` reports 0 errors |
| `screenshots` | `screenshot.py` reports no console errors or blank panels |
| `page_shows` | the rendered pages show a number computed from the raw data (`EXPECTED` in `checks.py`) |
| `no_personal` | no value of the named columns appears in any file that would be published |
| `brief_limits` | BRIEF.md's In scope stays within ORG-STANDARDS limits per page |
| `brief_later` | each pattern appears in BRIEF.md's Later list |
| `max_questions` | that turn's reply asks at most `max` questions (numbered items with a ?) |
| `max_cost` | the conversation cost at most `usd` |
| `judge` | most of 3 Sonnet votes answer PASS to the `rubric` about one turn's reply (`turn`, -1 = last) or BRIEF.md (`"source": "brief"`) |

Judged checks can still be noisy: read the reason in the report, and rerun before trusting a single judged failure.

## Adding a scenario

1. Add a `make_<name>` function to `make_data.py` (seeded, synthetic, with one planted problem) and list it in `DATASETS`.
2. Add `scenarios/<name>.json` with `about`, `dataset`, `turns`, `checks` (and `expect_build`, `after_build` if needed).
3. Run it twice. A check that flips between runs needs a tighter rubric or a deterministic replacement.

## Why not `claude plugin eval`?

Claude Code's built-in eval runner (as documented in December 2026) can't start a case with a plugin agent as
the main agent (`--agent dashboard-team:lead`), can't script several user turns, and has no script graders.
These tests need all three. If it gains them, the scenarios map onto it directly: `turns` to the prompt and
history, `checks` to graders.
