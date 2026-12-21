#!/usr/bin/env python3
"""Opens a dashboard in headless Chrome, Chromium or Edge, the way a user would, and reports what it sees.

Usage: python3 screenshot.py <dashboard folder> <output folder>

For each page (every .html file at the top of the folder, index.html first) it:
  - takes a desktop and a phone screenshot with the default filters, and a dark one (<page>-dark.png)
    if the dashboard follows the device's dark setting,
  - opens the page once for every value of every filter (<select name="..."> read from ?name=value)
    and takes a desktop screenshot of each,
  - lists browser console messages, panels left blank or showing a state message ("No data...",
    "Couldn't..."), and filters whose values don't change the page.
Prints image paths and findings. Exit 3 if no browser is available. Standard library only.
"""
import functools
import html
import re
import shutil
import subprocess
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

BROWSERS = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "msedge"]
MAX_VALUES_PER_FILTER = 8
MAX_STATES_PER_PAGE = 16
# Headless Chrome won't make a window narrower than about 500px, so the phone view is a 390px-wide frame
# inside a wider window: the page inside lays out at a real phone width.
PHONE_WIDTH = 390
PHONE_FRAME = "/__phone__"


def find_browser():
    return next((b for b in BROWSERS if shutil.which(b)), None)


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlparse(self.path)
        if url.path != PHONE_FRAME:
            return super().do_GET()
        page = quote(parse_qs(url.query).get("page", ["index.html"])[0])
        body = (f'<!doctype html><body style="margin:0;background:#fff">'
                f'<iframe src="/{page}" style="border:0;width:{PHONE_WIDTH}px;height:1600px"></iframe>').encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(root):
    server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=str(root)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def chrome(browser, *args):
    base = [browser, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars", "--virtual-time-budget=5000"]
    return subprocess.run(base + list(args), capture_output=True, text=True, timeout=60)


def load(browser, url):
    """Returns (rendered DOM, console messages)."""
    r = chrome(browser, "--enable-logging=stderr", "--v=0", "--dump-dom", url)
    console = [re.sub(r"^.*:CONSOLE[^\]]*\]\s*", "", line) for line in r.stderr.splitlines() if ":CONSOLE" in line]
    return r.stdout, console


def shoot(browser, url, size, path, *flags):
    chrome(browser, *flags, f"--window-size={size}", f"--screenshot={path}", url)
    return path


def has_dark_mode(root):
    """True when the dashboard's code follows the device's dark setting."""
    for path in root.rglob("*"):
        if path.suffix in {".css", ".js"} and "vendor" not in path.parts and path.is_file():
            if "prefers-color-scheme" in path.read_text(encoding="utf-8", errors="ignore"):
                return True
    return False


def spread(values, n):
    """At most n values, evenly spaced, always with the first and last (the oldest month is the likeliest blank)."""
    if len(values) <= n:
        return values
    return [values[round(i * (len(values) - 1) / (n - 1))] for i in range(n)]


def filters(dom):
    """{name: [option values]} for every <select name> in the rendered page."""
    found = {}
    for m in re.finditer(r"<select\b([^>]*)>(.*?)</select>", dom, re.S):
        name = re.search(r"\bname=\"([^\"]+)\"", m.group(1))
        if name:
            found[name.group(1)] = [html.unescape(v) for v in re.findall(r"<option\b[^>]*\bvalue=\"([^\"]*)\"", m.group(2))]
    return found


def unnamed_selects(dom):
    ids = []
    for m in re.finditer(r"<select\b([^>]*)>", dom):
        if not re.search(r"\bname=", m.group(1)):
            ident = re.search(r"\bid=\"([^\"]*)\"", m.group(1))
            ids.append(ident.group(1) if ident else "?")
    return ids


def panel_problems(dom):
    """Panels (data-brief K/C/T) that show a state message or have an empty body."""
    problems = {}
    for m in re.finditer(r"<section\b[^>]*\bdata-brief=\"([KCTX]\d+)\"[^>]*>(.*?)</section>", dom, re.S):
        item, body = m.group(1), m.group(2)
        state = re.search(r"class=\"state\"[^>]*>(.*?)<", body, re.S)
        if state:
            problems[item] = f"shows \"{html.unescape(state.group(1).strip())}\""
        elif re.search(r"class=\"panel-body\"[^>]*>\s*</div>", body):
            problems[item] = "is empty"
        elif (points := re.search(r"data-points=\"(\d+)\"", body)) and int(points.group(1)) < 2:
            problems[item] = f"draws a chart with {points.group(1)} point(s): a comparison the filter has narrowed to one"
    return problems


def visible_text(dom):
    """Page text and aria-labels, without the filter menus, to tell whether a filter changed anything."""
    dom = re.sub(r"<select\b.*?</select>|<script\b.*?</script>", "", dom, flags=re.S)
    labels = " ".join(re.findall(r"aria-label=\"([^\"]*)\"", dom))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", dom)) + labels


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "all"


def main():
    if len(sys.argv) != 3:
        print(__doc__.strip().splitlines()[2])
        return 2
    root, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    browser = find_browser()
    if not browser:
        print("No Chrome, Chromium or Edge found: skipping screenshots.")
        return 3
    pages = sorted((p.name for p in root.glob("*.html")), key=lambda n: (n != "index.html", n))
    if not pages:
        print(f"No .html pages in {root}")
        return 2
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()

    dark = has_dark_mode(root)
    server = serve(root)
    port = server.server_address[1]
    findings = []
    try:
        for page in pages:
            name = Path(page).stem
            url = f"http://127.0.0.1:{port}/{page}"
            dom, console = load(browser, url)
            print(shoot(browser, url, "1440,1000", out / f"{name}-desktop.png"))
            phone_url = f"http://127.0.0.1:{port}{PHONE_FRAME}?page={quote(page)}"
            print(shoot(browser, phone_url, f"{PHONE_WIDTH},1600", out / f"{name}-phone.png"))
            if dark:
                print(shoot(browser, url, "1440,1000", out / f"{name}-dark.png", "--blink-settings=preferredColorScheme=0"))
            findings += [f"{page}: console: {c}" for c in console]
            findings += [f"{page}: {item} {problem}" for item, problem in panel_problems(dom).items()]
            for sel in unnamed_selects(dom):
                findings.append(f"{page}: <select id=\"{sel}\"> has no name attribute, so its values weren't tested")
            default_text = visible_text(dom)
            notes = []
            states = 0
            for fname, values in filters(dom).items():
                changed = False
                for value in spread(values, MAX_VALUES_PER_FILTER):
                    if states >= MAX_STATES_PER_PAGE:
                        break
                    states += 1
                    state_url = f"{url}?{quote(fname)}={quote(value)}"
                    label = f"{page}?{fname}={value or '(blank)'}"
                    sdom, sconsole = load(browser, state_url)
                    print(shoot(browser, state_url, "1440,1000", out / f"{name}--{slug(fname)}-{slug(value)}.png"))
                    findings += [f"{label}: console: {c}" for c in sconsole]
                    findings += [f"{label}: {item} {problem}" for item, problem in panel_problems(sdom).items()]
                    changed |= visible_text(sdom) != default_text
                if len(values) > 1 and not changed:
                    findings.append(f"{page}: filter '{fname}' showed the same page for every value (not read from the URL, or not wired up)")
                if len(values) > MAX_VALUES_PER_FILTER:
                    notes.append(f"{page}: filter '{fname}' has {len(values)} values; tested {MAX_VALUES_PER_FILTER} "
                                 "spread across them, including the first and last")
            for n in notes:
                print(f"Note: {n}")
    finally:
        server.shutdown()

    if findings:
        print("\nFindings (each one needs a fix or a reason):")
        for f in findings:
            print(f"  {f}")
    else:
        print("\nEvery page and filter value loaded with no console messages and no blank or empty panels.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
