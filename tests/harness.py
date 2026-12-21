#!/usr/bin/env python3
"""Runs the dashboard-team lead agent through scripted conversations and grades the result.

Usage: python3 harness.py [scenario ...] [--model sonnet] [--jobs 1] [--budget 4]
       python3 harness.py --list

Each scenario (scenarios/<name>.json) gets a fresh folder with its dataset, then the lead agent is run
with `claude -p --agent dashboard-team:lead`, one turn per scripted user message (--resume keeps the
conversation). Then the checks run: deterministic ones (checker, screenshots, numbers on the page,
personal data, brief limits) and judged ones (a Sonnet call with a one-line rubric, best of 3).
Results go to .runs/<timestamp>/: each scenario's folder, transcript (saved after every turn) and result.json
(saved when it finishes), and a report.md rewritten after every scenario, so a run that dies keeps what it did.
If a turn fails because credits or the sign-in ran out, no new scenarios start. Finish a run that stopped with
--resume .runs/<timestamp>: finished scenarios are kept, finished conversations are only graded, and
unfinished conversations start again.
Every run costs real money: see README.md for typical costs.
"""
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import checks

TESTS = Path(__file__).resolve().parent
PLUGIN = TESTS.parent / "plugins" / "dashboard-team"
# Pre-approved so the run needs no human. python3 stays open because the review writes its own scripts to
# recheck numbers; bash only runs the starter script. Run on a machine or CI runner without other secrets.
ALLOWED_TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Skill", "Agent", "Bash(python3:*)",
                 "Bash(bash */new-dashboard.sh *)", "Bash(cp:*)", "Bash(mv:*)", "Bash(ls:*)", "Bash(head:*)",
                 "Bash(wc:*)", "Bash(mkdir:*)", "Bash(cat:*)"]
# Environment variables the agent's commands don't get: anything that looks like a credential, except the
# Claude Code sign-in itself.
SECRET_ENV = re.compile(r"TOKEN|SECRET|PASSWORD|API_?KEY|ACCESS_?KEY|CREDENTIAL|^AWS_|^AZURE_|^ARM_|^GH_|^GITHUB_", re.I)
BUILD_NUDGE = "Yes, that looks right. Go ahead and build it."
MAX_NUDGES = 2
# A turn error with one of these means later turns would fail too: stop starting scenarios.
FATAL = re.compile(r"credit|usage limit|rate.?limit|quota|authenticat|log ?in again|billing|overloaded", re.I)
STOP = threading.Event()
REPORT_LOCK = threading.Lock()


class Stopped(Exception):
    pass


def claude():
    path = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
    if not Path(path).exists():
        sys.exit("Claude Code CLI not found (claude).")
    return path


def run_turn(work, prompt, session, args):
    cmd = [claude(), "-p", "--model", args.model, "--plugin-dir", str(PLUGIN), "--agent", "dashboard-team:lead",
           "--max-budget-usd", str(args.budget), "--output-format", "json", "--allowedTools", *ALLOWED_TOOLS]
    if session:
        cmd += ["--resume", session]
    started = time.time()
    env = {k: v for k, v in os.environ.items() if not SECRET_ENV.search(k) or k.startswith(("ANTHROPIC_", "CLAUDE_CODE_"))}
    proc = subprocess.run(cmd + ["--", prompt], cwd=work, env=env, capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=args.turn_timeout)
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        out = {"result": f"(no JSON output; exit {proc.returncode}) {proc.stderr[-500:]}", "is_error": True}
    return {"prompt": prompt, "reply": out.get("result", ""), "session": out.get("session_id", session),
            "cost": out.get("total_cost_usd") or 0, "turns": out.get("num_turns"), "error": out.get("is_error", False),
            "seconds": round(time.time() - started), "files": file_hashes(work)}


def file_hashes(folder):
    """{relative path: sha1} for every file, to tell what a turn created or changed."""
    return {str(p.relative_to(folder)): hashlib.sha1(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file() and ".review" not in p.parts}


def run_scenario(label, args, out_dir):
    name = label.split("#")[0]
    scenario = json.loads((TESTS / "scenarios" / f"{name}.json").read_text())
    folder = out_dir / label.replace("#", "-")
    work = folder / "work"
    if (folder / "turns-done").exists():  # the conversation finished before the run stopped: only grade it
        return grade(label, scenario, folder, json.loads((folder / "turns.json").read_text()))
    shutil.rmtree(folder, ignore_errors=True)  # an unfinished conversation starts again
    work.mkdir(parents=True)
    if scenario.get("dataset"):
        subprocess.run([sys.executable, str(TESTS / "make_data.py"), scenario["dataset"], str(work)], check=True)
    fixture = folder / "fixture"
    shutil.copytree(work, fixture)  # untouched copy, for the checks
    turns, session = [], None

    def turn(prompt):
        if STOP.is_set():
            raise Stopped("stopped before this turn")
        turns.append(run_turn(work, prompt, turns[-1]["session"] if turns else None, args))
        (folder / "turns.json").write_text(json.dumps(turns, indent=1))
        if turns[-1]["error"] and FATAL.search(turns[-1]["reply"]):
            STOP.set()
            raise Stopped(turns[-1]["reply"][:200])

    for prompt in scenario["turns"]:
        turn(prompt)
    nudges = 0
    built_when = scenario.get("built_when", "index.html")  # a glob: the file that exists once it's built
    while scenario.get("expect_build") and not any(work.glob(built_when)) and nudges < MAX_NUDGES:
        turn(BUILD_NUDGE)
        nudges += 1
    for prompt in scenario.get("after_build", []):
        turn(prompt)
    (folder / "turns-done").touch()
    return grade(label, scenario, folder, turns)


def grade(label, scenario, folder, turns):
    try:
        results = checks.run_all(scenario, folder / "work", folder / "fixture", turns, PLUGIN)
    except checks.JudgeUnavailable as e:
        STOP.set()
        raise Stopped(f"judge unavailable, conversation kept: {e}") from None
    run = {"name": label, "turns": turns, "results": results, "cost": sum(t["cost"] for t in turns)}
    (folder / "result.json").write_text(json.dumps(run, indent=1))
    return run


def run_safely(label, args, out_dir, labels):
    """Runs one scenario and rewrites report.md. A crash or a stop is reported, not raised."""
    folder = out_dir / label.replace("#", "-")
    if (folder / "result.json").exists():  # finished in an earlier, interrupted run
        return
    if STOP.is_set():
        return
    try:
        run_scenario(label, args, out_dir)
        status = "done"
    except Stopped as e:
        status = f"stopped: {e}"
    except Exception as e:  # noqa: BLE001 -- one broken scenario shouldn't lose the others
        status = f"crashed: {type(e).__name__}: {e}"
    print(f"{label}: {status}", flush=True)
    with REPORT_LOCK:
        report(out_dir, labels)


def report(out_dir, labels):
    """Writes report.md from every saved result.json; scenarios without one are listed as not finished."""
    lines = [f"# Test run {out_dir.name}", ""]
    total_cost, failed, unfinished = 0, 0, []
    for label in labels:
        folder = out_dir / label.replace("#", "-")
        if not (folder / "result.json").exists():
            unfinished.append(label)
            spent = sum(t["cost"] for t in json.loads((folder / "turns.json").read_text())) \
                if (folder / "turns.json").exists() else 0
            total_cost += spent
            continue
        run = json.loads((folder / "result.json").read_text())
        total_cost += run["cost"]
        passed = sum(r["pass"] for r in run["results"])
        failed += len(run["results"]) - passed
        lines.append(f"## {run['name']}: {passed}/{len(run['results'])} checks passed, ${run['cost']:.2f}, "
                     f"{len(run['turns'])} turns")
        for r in run["results"]:
            lines.append(f"- {'PASS' if r['pass'] else 'FAIL'} {r['check']}: {r['detail']}")
        lines.append("")
    summary = f"Total cost ${total_cost:.2f}. {failed} check(s) failed."
    if unfinished:
        summary += (f" Not finished: {', '.join(unfinished)}. "
                    f"Run again with --resume {os.path.relpath(out_dir, TESTS)}")
    lines.insert(1, summary)
    (out_dir / "report.md").write_text("\n".join(lines) + "\n")
    return failed, unfinished


def main():
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("scenarios", nargs="*", help="scenario names (default: all)")
    parser.add_argument("--model", default="sonnet", help="model for the lead agent (default: sonnet)")
    parser.add_argument("--jobs", type=int, default=1, help="scenarios run at once (default: 1, so each one finishes before the next starts)")
    parser.add_argument("--budget", type=float, default=4, help="max USD per turn (default: 4)")
    parser.add_argument("--turn-timeout", type=int, default=1800, help="seconds per turn (default: 1800)")
    parser.add_argument("--judge-model", default=checks.JUDGE["model"], help="model for judged checks (default: sonnet)")
    parser.add_argument("--votes", type=int, default=checks.JUDGE["votes"], help="judge votes per check (default: 3)")
    parser.add_argument("--repeat", type=int, default=1, help="run each scenario this many times (default: 1)")
    parser.add_argument("--resume", metavar="RUN_DIR", help="finish an interrupted run: keep its finished scenarios, "
                        "rerun the rest (pass the same scenarios and --repeat as before)")
    parser.add_argument("--list", action="store_true", help="list scenarios and exit")
    args = parser.parse_args()
    available = sorted(p.stem for p in (TESTS / "scenarios").glob("*.json"))
    if args.list:
        for name in available:
            print(f"{name}: {json.loads((TESTS / 'scenarios' / f'{name}.json').read_text())['about']}")
        return 0
    checks.JUDGE.update(model=args.judge_model, votes=args.votes)
    names = args.scenarios or available
    unknown = set(names) - set(available)
    if unknown:
        sys.exit(f"Unknown scenario(s): {', '.join(sorted(unknown))}. Try --list.")
    if args.resume:
        out_dir = Path(args.resume).resolve()
        if not out_dir.is_dir():
            sys.exit(f"No run folder at {out_dir}")
    else:
        out_dir = TESTS / ".runs" / dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        out_dir.mkdir(parents=True)
    print(f"Running {len(names)} scenario(s) with {args.model}; results in {out_dir}", flush=True)
    labels = [f"{n}#{i + 1}" if args.repeat > 1 else n for n in names for i in range(args.repeat)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(lambda label: run_safely(label, args, out_dir, labels), labels))
    failed, unfinished = report(out_dir, labels)
    print((out_dir / "report.md").read_text())
    if STOP.is_set():
        print("Stopped early: a turn failed on credits, limits or sign-in. Fix that, then use --resume.")
    return 1 if failed or unfinished else 0


if __name__ == "__main__":
    sys.exit(main())
