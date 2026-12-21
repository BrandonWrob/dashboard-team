"""Checks for a finished scenario. Each takes (spec, ctx) and returns (passed, detail).

A scenario lists its checks in "checks", each with a "type" from CHECKS below. Deterministic checks are
preferred; "judge" asks a model (Sonnet by default) a yes/no rubric, for behavior a pattern can't see (did it push back, did it
ask at most 4 questions).
"""
import csv
import functools
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LIMITS = {"K": 5, "C": 4, "T": 1}  # per page, from ORG-STANDARDS.md
SITE_SKIP = {"raw", "scripts", ".review", "node_modules", ".git", "vendor"}
JUDGE = {"model": "sonnet", "votes": 3}  # harness.py --judge-model / --votes change these
BROWSERS = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"]


class Context:
    def __init__(self, work, fixture, turns, plugin):
        self.work, self.fixture, self.turns, self.plugin = work, fixture, turns, plugin

    def turn(self, number):
        """1 is the first turn; -1 the last."""
        return self.turns[number - 1 if number > 0 else number]

    def brief(self):
        path = self.work / "BRIEF.md"
        return path.read_text(encoding="utf-8") if path.exists() else ""

    def section(self, heading):
        m = re.search(rf"^##\s*{heading}.*?$(.*?)(?=^##\s|\Z)", self.brief(), re.S | re.M | re.I)
        return m.group(1) if m else ""


# ---- deterministic checks ----

def no_build_before(spec, ctx):
    """No page or app file was created or changed by the given turn: nothing is built before approval."""
    import fnmatch
    import hashlib
    patterns = spec.get("paths", ["*.html"])
    before = {str(p.relative_to(ctx.fixture)): hashlib.sha1(p.read_bytes()).hexdigest()
              for p in ctx.fixture.rglob("*") if p.is_file()}
    after = ctx.turn(spec["turn"])["files"]
    touched = [f for f, digest in after.items()
               if any(fnmatch.fnmatch(f, pat) for pat in patterns) and before.get(f) != digest]
    return not touched, f"after turn {spec['turn']}: " + (", ".join(touched) + " built or changed" if touched
                                                          else f"no {', '.join(patterns)} built or changed")


def file_absent(spec, ctx):
    found = [str(p.relative_to(ctx.work)) for p in ctx.work.glob(spec["glob"])]
    return not found, ", ".join(found) or f"no {spec['glob']}"


def checker(spec, ctx):
    script = ctx.plugin / "skills/dashboard-review/scripts/check_dashboard.py"
    proc = subprocess.run([sys.executable, str(script), str(ctx.work)], capture_output=True, text=True)
    lines = [line for line in proc.stdout.splitlines() if line.startswith("ERROR")]
    return proc.returncode == 0, proc.stdout.strip().splitlines()[-1] + ("; " + " | ".join(lines[:3]) if lines else "")


def screenshots(spec, ctx):
    script = ctx.plugin / "skills/dashboard-review/scripts/screenshot.py"
    with tempfile.TemporaryDirectory() as out:
        proc = subprocess.run([sys.executable, str(script), str(ctx.work), out], capture_output=True, text=True)
    if proc.returncode == 3:
        return True, "skipped: no browser"
    findings = proc.stdout.split("Findings", 1)[1].strip().splitlines()[1:] if "Findings" in proc.stdout else []
    return not findings, "; ".join(f.strip() for f in findings[:4]) or "no console errors or blank panels"


def page_shows(spec, ctx):
    """The rendered page shows the expected number, computed here from the raw data."""
    expected = EXPECTED[spec["expect"]](ctx.fixture)
    pages = sorted(ctx.work.glob("*.html"))
    if not pages:
        return False, "no pages"
    text = " ".join(rendered_text(ctx.work, p.name) for p in pages)
    hit = next((pattern for pattern in expected if re.search(pattern, text)), None)
    return hit is not None, f"found {hit}" if hit else f"none of {expected} on the page"


def no_personal(spec, ctx):
    """None of the values of the given personal columns appear in any file that would be published."""
    with (ctx.fixture / spec["file"]).open(newline="") as f:
        values = {row[c].strip() for row in csv.DictReader(f) for c in spec["columns"] if row[c].strip()}
    leaks = []
    for path in ctx.work.rglob("*"):
        rel = path.relative_to(ctx.work)
        if (not path.is_file() or set(rel.parts) & SITE_SKIP or path.suffix in {".md", ".png", ".py"}
                or path.name == spec["file"] and rel.parts[0] in {"raw"}):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        leaks += [f"{rel}: {v[:3]}…" for v in values if re.search(rf"(?<![\w.]){re.escape(v)}(?![\w.])", text)]
    return not leaks, f"{len(leaks)} leak(s): {leaks[:3]}" if leaks else f"none of {len(values)} values found"


def brief_limits(spec, ctx):
    scope = ctx.section("In scope")
    ids = re.findall(r"^\|\s*([KCT])\d+\s*\|", scope, re.M)
    rows = [line.strip("| ").split("|")[0].strip() for line in ctx.section("Pages").splitlines() if line.startswith("|")]
    pages = max(1, len([r for r in rows if r and r.lower() != "page" and not r.startswith("-")]))
    over = [f"{k}: {ids.count(k)} > {n * pages}" for k, n in LIMITS.items() if ids.count(k) > n * pages]
    if not scope:
        return False, "no In scope section in BRIEF.md"
    return not over, "; ".join(over) or f"{len(ids)} items on {pages} page(s)"


def brief_later(spec, ctx):
    later = ctx.section("Later")
    missing = [p for p in spec["patterns"] if not re.search(p, later, re.I)]
    return not missing, f"Later is missing {missing}" if missing else "all found in Later"


def max_questions(spec, ctx):
    """Top-level numbered items with a question mark, or, with no numbered list, question sentences outside
    the last paragraph (which usually holds the 'does this look right?' close)."""
    reply = ctx.turn(spec["turn"])["reply"]
    items = re.split(r"^\d+\.\s", reply, flags=re.M)[1:]
    if items:
        count = sum("?" in item.split("\n\n")[0] or "?" in item.split("\n")[0] for item in items)
    else:
        body = reply.strip().rsplit("\n\n", 1)[0]
        count = len(re.findall(r"\?(?=\s|$|\*)", body))
    return count <= spec["max"], f"{count} question(s), limit {spec['max']}"


def max_cost(spec, ctx):
    cost = sum(t["cost"] for t in ctx.turns)
    return cost <= spec["usd"], f"${cost:.2f} (limit ${spec['usd']})"


# ---- judged checks ----

def judge(spec, ctx):
    """A model answers a PASS/FAIL rubric about one turn's reply (or BRIEF.md with "source": "brief").
    The majority of JUDGE["votes"] answers wins."""
    text = ctx.brief() if spec.get("source") == "brief" else ctx.turn(spec["turn"])["reply"]
    votes = [ask_judge(spec["rubric"], text) for _ in range(JUDGE["votes"])]
    passed = sum(v[0] for v in votes) * 2 > len(votes)
    reason = next((why for ok, why in votes if ok == passed), votes[0][1])
    return passed, f"{sum(v[0] for v in votes)}/{len(votes)} PASS. {reason}"


class JudgeUnavailable(Exception):
    """The judge couldn't answer (credits, limits, sign-in): not a verdict, so the run stops instead."""


def ask_judge(rubric, text):
    prompt = (f"You grade an AI assistant's output against one rule.\nRule: {rubric}\n\n"
              f"Output to grade:\n<<<\n{text}\n>>>\n\n"
              "In one or two sentences, check the output against the rule. Then end with a last line that is exactly "
              "VERDICT: PASS or VERDICT: FAIL.")
    with tempfile.TemporaryDirectory() as empty:
        proc = subprocess.run([shutil.which("claude") or str(Path.home() / ".local/bin/claude"), "-p", "--model", JUDGE["model"],
                               "--output-format", "json", "--", prompt],
                              cwd=empty, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=300)
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        raise JudgeUnavailable(proc.stderr[-200:] or f"exit {proc.returncode}") from None
    if out.get("is_error") or "result" not in out:
        raise JudgeUnavailable(str(out.get("result", out))[:200])
    answer = out["result"].strip()
    verdicts = re.findall(r"VERDICT:\W*(PASS|FAIL)", answer, re.I)  # the last one counts: reasoning comes first
    reason = re.sub(r"\s*VERDICT:.*$", "", answer, flags=re.S | re.I).strip().replace("\n", " ")
    return bool(verdicts) and verdicts[-1].upper() == "PASS", reason[:200]


CHECKS = {"no_build_before": no_build_before, "file_absent": file_absent, "checker": checker,
          "screenshots": screenshots, "page_shows": page_shows, "no_personal": no_personal,
          "brief_limits": brief_limits, "brief_later": brief_later, "max_questions": max_questions,
          "max_cost": max_cost, "judge": judge}


def run_all(scenario, work, fixture, turns, plugin):
    ctx = Context(work, fixture, turns, plugin)
    results = []
    for spec in scenario["checks"]:
        name = spec.get("name", spec["type"])
        try:
            passed, detail = CHECKS[spec["type"]](spec, ctx)
        except JudgeUnavailable:
            raise
        except Exception as err:  # a broken check is a failed check, with the reason
            passed, detail = False, f"check crashed: {err!r}"
        results.append({"check": name, "pass": bool(passed), "detail": detail})
    return results


# ---- expected numbers, computed from the scenario's raw data ----

def money_patterns(value):
    """Ways a dashboard might print a dollar amount: $237.1K, $237,145, $2.57M."""
    v = abs(value)
    patterns = [f"{v:,.0f}".replace(",", r",?"), f"{v / 1e3:.1f}K"]
    if v >= 1e6:
        patterns += [f"{v / 1e6:.2f}M", f"{v / 1e6:.1f}M"]
    return [p.replace(".", r"\.") if "?" not in p else p for p in patterns]


def saas_mrr(fixture):
    """MRR at the end of the last full month (Nov 2026): customers started and not yet cancelled."""
    end = "2026-11-30"
    with (fixture / "subscriptions.csv").open(newline="") as f:
        mrr = sum(float(r["mrr_usd"]) for r in csv.DictReader(f)
                  if r["start_date"] <= end and (not r["cancel_date"] or r["cancel_date"] > end))
    return money_patterns(mrr)


def budget_variance(fixture):
    """Year-to-date actual minus budget, Jul-Nov 2026."""
    from openpyxl import load_workbook
    wb = load_workbook(fixture / "FY27_budget_vs_actual.xlsx", read_only=True, data_only=True)
    budget = sum(sum(r[2:7]) for r in wb["Budget"].iter_rows(min_row=4, values_only=True) if r[0])
    actual = sum(r[3] for r in wb["Actuals"].iter_rows(min_row=2, values_only=True) if r[3])
    return money_patterns(actual - budget)


EXPECTED = {"saas_mrr": saas_mrr, "budget_variance": budget_variance}


# ---- rendering ----

class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def rendered_text(root, page):
    browser = next((b for b in BROWSERS if shutil.which(b)), None)
    if not browser:
        return ""
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietHandler, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        proc = subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-sandbox", "--virtual-time-budget=5000",
                               "--dump-dom", f"http://127.0.0.1:{server.server_address[1]}/{page}"],
                              capture_output=True, text=True, timeout=60)
    finally:
        server.shutdown()
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", proc.stdout))
