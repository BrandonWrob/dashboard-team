#!/usr/bin/env python3
"""Turns the raw export into data/dashboard.json, the only data file the page reads.

Usage: python3 scripts/build_data.py [raw export]   (default: raw/sample.csv)

Run it every time the data is refreshed. It reads the export (CSV, Excel .xlsx or JSON), keeps only the
columns the dashboard shows, cleans them (dates in any common format, "$1,234" numbers, stray spaces,
duplicate rows), and writes the result with a summary of what it dropped and why. The raw export stays in
raw/, which is never published or committed. Standard library only, apart from openpyxl for .xlsx.
"""
import csv
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = ROOT / "raw" / "sample.csv"
OUTPUT = ROOT / "data" / "dashboard.json"
IS_SAMPLE = True  # set to False once the dashboard reads real data

# The columns the page uses, as {name in the export: name in dashboard.json}. Nothing else is written out.
COLUMNS = {"date": "date", "region": "region", "orders": "orders", "revenue": "revenue"}
TEXT_COLUMNS = ["region"]  # spellings that differ only by case or spaces are merged
DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%d-%b-%Y", "%d %b %Y", "%Y/%m/%d", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S"]


def read_rows(path):
    """The export as a list of {column: value} dicts."""
    suffix = path.suffix.lower()
    if suffix in (".csv", ".tsv", ".txt"):
        with path.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f, dialect="excel-tab" if suffix == ".tsv" else "excel"))
    if suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else next(v for v in data.values() if isinstance(v, list))
    if suffix in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        rows = load_workbook(path, read_only=True, data_only=True).active.iter_rows(values_only=True)
        header = [str(h).strip() for h in next(rows)]
        return [dict(zip(header, r)) for r in rows]
    sys.exit(f"Can't read {path.name}: use CSV, Excel (.xlsx) or JSON.")


def to_date(value):
    if isinstance(value, dt.datetime):
        return value.date()
    if isinstance(value, dt.date):
        return value
    text = str(value or "").strip()
    for fmt in DATE_FORMATS:
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    return None


def to_number(value):
    if isinstance(value, (int, float)):
        return value
    text = re.sub(r"[$€£,\s]", "", str(value or ""))
    negative = text.startswith("(") and text.endswith(")")
    try:
        number = float(text.strip("()"))
    except ValueError:
        return None
    number = -number if negative else number
    return int(number) if number.is_integer() else number


def to_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def merge_spellings(rows, column):
    """'mall' and 'Mall ' become the most common spelling, 'Mall'."""
    counts = Counter(r[column] for r in rows)
    best = {}
    for spelling, _ in counts.most_common():
        best.setdefault(spelling.lower(), spelling)
    for r in rows:
        r[column] = best[r[column].lower()]


def clean(raw_rows):
    """Typed rows with only the dashboard's columns, and a count of what was dropped and why."""
    dropped = Counter()
    rows, seen = [], set()
    for raw in raw_rows:
        key = tuple(str(v) for v in raw.values())
        if key in seen:
            dropped["exact duplicate row"] += 1
            continue
        seen.add(key)
        date = to_date(raw.get("date"))
        if date is None:
            dropped["unreadable date"] += 1
            continue
        rows.append({
            COLUMNS["date"]: date.isoformat(),
            COLUMNS["region"]: to_text(raw.get("region")) or "Unknown",
            COLUMNS["orders"]: to_number(raw.get("orders")),
            COLUMNS["revenue"]: to_number(raw.get("revenue")),
        })
    for column in TEXT_COLUMNS:
        merge_spellings(rows, COLUMNS[column])
    return rows, dropped


def main():
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SOURCE
    raw_rows = read_rows(source)
    rows, dropped = clean(raw_rows)
    if not rows:
        sys.exit(f"No usable rows in {source.name}: {dict(dropped)}")
    meta = {
        "source": source.name,
        "isSample": IS_SAMPLE,
        "asOf": max(r["date"] for r in rows),
        "builtAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "rowsRead": len(raw_rows),
        "rowsUsed": len(rows),
        "dropped": dict(dropped),
    }
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps({"meta": meta, "rows": rows}, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)}: {len(rows):,} rows from {source.name}, data as of {meta['asOf']}.")
    for reason, count in dropped.items():
        print(f"  dropped {count:,}: {reason}")


if __name__ == "__main__":
    main()
