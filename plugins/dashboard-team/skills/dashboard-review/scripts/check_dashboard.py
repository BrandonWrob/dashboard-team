#!/usr/bin/env python3
"""Deterministic checks for a dashboard built with the dashboard-team plugin.

Usage: python3 check_dashboard.py <dashboard folder>

Prints one line per finding and exits 1 if any ERROR was found. Standard library only.
Checks scope (every panel traces to BRIEF.md and back), the design-token rules,
and common leftovers. Works best on the static starter; on other stacks it checks
what it can find (HTML, CSS, JS/TS/JSX/TSX/Vue/Svelte files).
"""
import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", "vendor", "dist", "build", ".git", ".venv", "__pycache__"}
CODE_EXT = {".html", ".css", ".js", ".mjs", ".ts", ".jsx", ".tsx", ".vue", ".svelte", ".scss"}
ID_RE = re.compile(r"\b([KCTFX]\d{1,2})\b")
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF]")
COLOR_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(")
SECRET_RE = re.compile(r"(api[_-]?key|secret|password|connectionstring|accountkey)\s*[:=]\s*['\"][^'\"]{6,}", re.I)

findings = []


def report(level, path, line, message):
    findings.append((level, f"{path}:{line}" if line else str(path), message))


def files(root):
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix in CODE_EXT and not (set(p.relative_to(root).parts) & SKIP_DIRS):
            yield p


def brief_ids(brief):
    """IDs from the In scope table only (not Later)."""
    text = brief.read_text(encoding="utf-8")
    m = re.search(r"^##\s*In scope.*?$(.*?)(?=^##\s)", text, re.S | re.M)
    if not m:
        report("ERROR", brief, 0, "No '## In scope' section found")
        return set(), text
    ids = set()
    for row in m.group(1).splitlines():
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if cells and re.fullmatch(r"[A-Z]\d{1,2}", cells[0]):
            ids.add(cells[0])
    return ids, text


def check_scope(root, sources):
    brief = root / "BRIEF.md"
    if not brief.exists():
        report("ERROR", root, 0, "BRIEF.md is missing: nothing to check the build against")
        return
    ids, text = brief_ids(brief)
    if not re.search(r"^Status:\s*approved", text, re.M | re.I):
        report("ERROR", brief, 0, "Brief is not marked 'Status: approved'")
    used = {}
    for path, src in sources.items():
        for m in re.finditer(r"data-brief=[\"']([^\"']+)[\"']", src):
            used.setdefault(m.group(1), []).append((path, f"{path.relative_to(root)}:{src.count(chr(10), 0, m.start()) + 1}"))
    for item_id, where in sorted(used.items()):
        if item_id not in ids:
            report("ERROR", where[0][1], 0, f"Panel data-brief=\"{item_id}\" is not in the brief's In scope table (scope creep, or the brief needs updating)")
        # A filter or a control (X) may repeat on several pages; a panel belongs to one place.
        if len(where) > 1 and not (item_id[0] in "FX" and len({p for p, _ in where}) == len(where)):
            report("WARN", where[1][1], 0, f"Brief item {item_id} appears on {len(where)} elements; expected one panel")
    for item_id in sorted(ids - used.keys()):
        report("ERROR", brief, 0, f"Brief item {item_id} has no element with data-brief=\"{item_id}\" (missing, or not tagged)")
    for path, src in sources.items():
        if path.suffix != ".html":
            continue
        for m in re.finditer(r"<section\b(?![^>]*data-brief)[^>]*>", src):
            report("ERROR", path.relative_to(root), src.count("\n", 0, m.start()) + 1, "<section> without data-brief: every panel must trace to a brief item")


def check_file(root, path, src):
    rel = path.relative_to(root)
    is_tokens = path.name.startswith("tokens.")
    lines = src.splitlines()
    for n, line in enumerate(lines, 1):
        code = line.split("//")[0] if path.suffix in {".js", ".mjs", ".ts", ".jsx", ".tsx"} else line
        if EMOJI_RE.search(line):
            report("ERROR", rel, n, "Emoji in the UI or code")
        if not is_tokens and COLOR_RE.search(code) and "var(--" not in code:
            report("ERROR", rel, n, "Raw color value: use a token from tokens.css")
        if not is_tokens and re.search(r"font-family\s*:", code) and "var(--" not in code:
            report("ERROR", rel, n, "font-family set outside tokens.css")
        if re.search(r"(linear|radial|conic)-gradient\(", code):
            report("ERROR", rel, n, "Gradient: the house style has none")
        if re.search(r"backdrop-filter|text-shadow", code):
            report("ERROR", rel, n, "Decorative effect (backdrop-filter / text-shadow)")
        if re.search(r"box-shadow\s*:(?!\s*none)", code):
            report("WARN", rel, n, "box-shadow: panels use borders, not shadows")
        m = re.search(r"border-radius\s*:\s*(\d+)px", code)
        if m and int(m.group(1)) > 8 and int(m.group(1)) < 999:
            report("WARN", rel, n, f"border-radius {m.group(1)}px is above the 8px maximum")
        if "!important" in code:
            report("WARN", rel, n, "!important")
        if re.search(r"\sstyle=[\"']", line) and path.suffix in {".html", ".vue", ".svelte"}:
            report("WARN", rel, n, "Inline style attribute: use a class")
        if re.search(r"\bconsole\.(log|debug|info)\(", code):
            report("ERROR", rel, n, "console.log left in")
        if re.search(r"\b(TODO|FIXME|XXX)\b|lorem ipsum|coming soon", line, re.I):
            report("ERROR", rel, n, "Leftover placeholder (TODO / lorem ipsum / coming soon)")
        if re.search(r"(doesn.t|does not|don.t|do not|won.t|isn.t|not) (apply|affected|change with|follow)", line, re.I) and re.search(r"filter|period|brand|region|select", line, re.I):
            report("ERROR", rel, n, "A panel that ignores a filter: every panel on a page must follow its filters (move it to another page; see design-system.md, Pages and filters)")
        if re.search(r"href=[\"']#[\"']", line):
            report("ERROR", rel, n, "Dead link href=\"#\"")
        if re.search(r"<script[^>]+src=[\"']https?://", line):
            report("WARN", rel, n, "Script from a CDN: vendor it so it works on locked-down networks")
        if re.search(r"\.innerHTML\s*=", code):
            report("WARN", rel, n, "innerHTML: use textContent for data from files or users")
        if SECRET_RE.search(line):
            report("ERROR", rel, n, "Looks like a secret or connection string in front-end code")
        if re.search(r"type=[\"']3d|\bpie3d\b|\bgauge\b", line, re.I):
            report("WARN", rel, n, "3D chart or gauge: see charts.md")
    if path.suffix in {".js", ".mjs", ".ts", ".jsx", ".tsx"} and len(lines) > 300:
        report("WARN", rel, 0, f"{len(lines)} lines: over the ~300 line guide; check the brief before splitting")


def check_html(root, sources):
    for path, src in sources.items():
        if path.suffix != ".html":
            continue
        rel = path.relative_to(root)
        for m in re.finditer(r"<canvas\b[^>]*>", src):
            if "aria-label" not in m.group(0):
                report("WARN", rel, src.count("\n", 0, m.start()) + 1, "<canvas> without aria-label (fine if JS sets it)")
        for m in re.finditer(r"<(select|input)\b[^>]*\bid=[\"']([^\"']+)", src):
            if f'for="{m.group(2)}"' not in src and f"for='{m.group(2)}'" not in src:
                report("ERROR", rel, src.count("\n", 0, m.start()) + 1, f"Control #{m.group(2)} has no <label for>")
        for m in re.finditer(r"<select\b[^>]*>", src):
            if not re.search(r"\bname=", m.group(0)):
                report("ERROR", rel, src.count("\n", 0, m.start()) + 1, "<select> without a name: filters keep their value in the URL (?name=value) so each one can be tested")
        for m in re.finditer(r"<button\b[^>]*>", src):
            report("WARN", rel, src.count("\n", 0, m.start()) + 1, "Button: make sure the brief lists what it does")


PERSONAL_RE = re.compile(r"(^|_|\b)(full_?name|first_?name|last_?name|e-?mail|phone|address|salary|pay|wage|ssn|"
                         r"birth|dob|gender|rating|employee_?id|patient|passport)(_|\b|$)", re.I)
DATA_EXT = {".csv", ".tsv", ".xlsx", ".xlsm", ".xls", ".json", ".parquet"}
NOT_DATA = {"package.json", "package-lock.json", "tsconfig.json", "staticwebapp.config.json", "manifest.json"}


def check_data(root):
    """Raw exports out of the published files; no personal columns in what the page reads."""
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if (not path.is_file() or path.suffix.lower() not in DATA_EXT or path.name in NOT_DATA
                or rel.parts[0] in {"data", "raw", ".review", "node_modules", ".git"} or set(rel.parts) & SKIP_DIRS):
            continue
        report("ERROR", rel, 0, "Data file outside data/ and raw/: it would be published with the site. "
                                "Move the raw export into raw/ (or out of the folder)")
    if (root / "raw").is_dir():
        ignore = (root / ".gitignore").read_text(encoding="utf-8") if (root / ".gitignore").exists() else ""
        if not re.search(r"^/?raw/?\s*$", ignore, re.M):
            report("ERROR", ".gitignore", 0, "raw/ is not in .gitignore: the raw export could be committed")
    for path in sorted((root / "data").glob("*")) if (root / "data").is_dir() else []:
        if path.suffix.lower() not in {".csv", ".json", ".tsv"}:
            continue
        head = path.read_text(encoding="utf-8", errors="replace")[:20000]
        names = set(re.findall(r"\"([A-Za-z_][\w ]{1,40})\"\s*:", head)) if path.suffix == ".json" else \
            set(c.strip() for c in head.splitlines()[0].split(",")) if head else set()
        personal = sorted(n for n in names if PERSONAL_RE.search(n))
        if personal:
            report("WARN", path.relative_to(root), 0, f"Looks like personal data reaches the page ({', '.join(personal)}). "
                                                      "If the brief doesn't need it, drop it in scripts/build_data.py")


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[2])
        return 2
    root = Path(sys.argv[1]).resolve()
    if not root.is_dir():
        print(f"Not a folder: {root}")
        return 2
    sources = {p: p.read_text(encoding="utf-8", errors="replace") for p in files(root)}
    if not sources:
        print(f"No HTML/CSS/JS files found under {root}")
        return 2
    check_scope(root, sources)
    for path, src in sources.items():
        check_file(root, path, src)
    check_html(root, sources)
    check_data(root)
    if (root / "data").exists() and not (root / "README.md").exists():
        report("ERROR", root, 0, "README.md missing: how to open it and update the data")

    errors = [f for f in findings if f[0] == "ERROR"]
    for level, where, message in sorted(findings, key=lambda f: (f[0] != "ERROR", f[1])):
        print(f"{level:5} {where}  {message}")
    print(f"\n{len(errors)} error(s), {len(findings) - len(errors)} warning(s) in {len(sources)} file(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
