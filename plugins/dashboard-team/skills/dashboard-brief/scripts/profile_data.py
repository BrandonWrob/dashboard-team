#!/usr/bin/env python3
"""Profiles a data file so the brief starts from facts: columns, types, blanks, date range, duplicates.

Usage: python3 profile_data.py <file> [<file> ...]

Reads CSV/TSV, JSON (a list of records, or an object holding one) and Excel .xlsx (every sheet; needs
openpyxl). For each column it prints the type it looks like, blanks, distinct values and the range.
Dates are read in every common format (2026-01-31, 01/31/2026, 31-Jan-2026, ...) and the formats found
are listed, so a mixed column shows its true range. Columns that look personal (names, emails, pay...)
are flagged and their values are never printed. Standard library only, apart from openpyxl for .xlsx.
"""
import csv
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path

PERSONAL = re.compile(r"name|e-?mail|phone|mobile|address|salary|pay|wage|ssn|social|birth|dob|gender|"
                      r"ethnic|religio|rating|diagnos|patient|passport|national.?id|iban|account.?n", re.I)
DATE_FORMATS = [("%Y-%m-%d", "2026-01-31"), ("%Y-%m-%dT%H:%M", "2026-01-31T14:05"), ("%Y-%m-%dT%H:%M:%S", "2026-01-31T14:05:00"),
                ("%Y-%m-%d %H:%M:%S", "2026-01-31 14:05:00"), ("%m/%d/%Y", "01/31/2026"), ("%d/%m/%Y", "31/01/2026"),
                ("%d-%b-%Y", "31-Jan-2026"), ("%d %b %Y", "31 Jan 2026"), ("%b %d, %Y", "Jan 31, 2026"),
                ("%Y/%m/%d", "2026/01/31"), ("%d.%m.%Y", "31.01.2026"), ("%b-%y", "Jan-26"), ("%Y-%m", "2026-01")]
NUMBER = re.compile(r"^\(?-?[$€£]?\s?-?[\d,]*\.?\d+\s?%?\)?$")
MAX_TEXT_VALUES = 12


def read_csv(path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    dialect = csv.Sniffer().sniff(text[:5000], delimiters=",;\t|") if text.strip() else csv.excel
    rows = list(csv.reader(text.splitlines(), dialect))
    return [(path.name, rows[0], rows[1:])] if rows else []


def read_json(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    tables = []
    if isinstance(data, list):
        tables.append((path.name, data))
    elif isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, list) and value and isinstance(value[0], dict):
                tables.append((f"{path.name} > {key}", value))
            elif not isinstance(value, (list, dict)):
                print(f"{path.name}: top-level field {key} = {value!r}")
    out = []
    for name, records in tables:
        header = list(dict.fromkeys(k for r in records if isinstance(r, dict) for k in r))
        out.append((name, header, [[r.get(k) if isinstance(r, dict) else None for k in header] for r in records]))
    return out


def read_xlsx(path):
    try:
        from openpyxl import load_workbook
    except ImportError:
        print(f"{path.name}: install openpyxl to read Excel files (pip install openpyxl), or save the sheets as CSV.")
        return []
    out = []
    for ws in load_workbook(path, read_only=True, data_only=True).worksheets:
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        rows = [r for r in rows if any(c not in (None, "") for c in r)]
        # The header is the first row that is mostly text and as wide as the rows below it (skips title rows).
        width = max((sum(c not in (None, "") for c in r) for r in rows), default=0)
        start = next((i for i, r in enumerate(rows)
                      if sum(isinstance(c, str) for c in r) >= max(2, width // 2)), 0)
        if start:
            print(f"{path.name} > {ws.title}: skipped {start} title row(s) above the header: "
                  + " | ".join(str(c) for r in rows[:start] for c in r if c not in (None, "")))
        if rows:
            header = [str(c) if c is not None else f"(column {i + 1})" for i, c in enumerate(rows[start])]
            out.append((f"{path.name} > {ws.title}", header, rows[start + 1:]))
    return out


def as_date(value):
    """(date, format label) or None."""
    if isinstance(value, (dt.datetime, dt.date)):
        return (value.date() if isinstance(value, dt.datetime) else value), "Excel date"
    if not isinstance(value, str):
        return None
    text = value.strip()
    for fmt, label in DATE_FORMATS:
        try:
            return dt.datetime.strptime(text, fmt).date(), label
        except ValueError:
            pass
    return None


def as_number(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str) and NUMBER.match(value.strip()):
        text = value.strip()
        negative = text.startswith("(") or "-" in text
        digits = re.sub(r"[^\d.]", "", text)
        try:
            return -float(digits) if negative else float(digits)
        except ValueError:
            return None
    return None


def blank(value):
    return value is None or (isinstance(value, str) and not value.strip())


def describe(name, values):
    filled = [v for v in values if not blank(v)]
    n_blank = len(values) - len(filled)
    personal = bool(PERSONAL.search(name))
    parts = []
    dates = [d for d in (as_date(v) for v in filled) if d]
    numbers = [x for x in (as_number(v) for v in filled) if x is not None]
    if filled and len(dates) >= 0.9 * len(filled):
        kind = "date"
        days = sorted(d for d, _ in dates)
        formats = Counter(f for _, f in dates)
        parts.append(f"{days[0]} to {days[-1]}")
        if len(formats) > 1 or "01/31/2026" in formats:
            parts.append("formats: " + ", ".join(f"{f} x{c}" for f, c in formats.most_common()))
        slash = [v for v in filled if isinstance(v, str) and re.match(r"^\d{1,2}/\d{1,2}/\d{4}$", v.strip())]
        if slash:
            first_over_12 = any(int(v.split("/")[0]) > 12 for v in slash)
            second_over_12 = any(int(v.split("/")[1]) > 12 for v in slash)
            order = ("day/month (first number goes above 12)" if first_over_12 and not second_over_12 else
                     "month/day (second number goes above 12)" if second_over_12 and not first_over_12 else
                     "ambiguous: ask the user")
            parts.append(f"slash dates look {order}")
        if len(dates) < len(filled):
            parts.append(f"{len(filled) - len(dates)} unreadable")
    elif filled and len(numbers) >= 0.9 * len(filled) and re.search(r"(^|_|\b)id$", name, re.I):
        kind = "id"
        parts.append(f"{len(set(map(str, filled)))} distinct")
    elif filled and len(numbers) >= 0.9 * len(filled):
        kind = "number"
        parts.append(f"{min(numbers):,.2f} to {max(numbers):,.2f}, total {sum(numbers):,.2f}")
        styled = sum(1 for v in filled if isinstance(v, str) and re.search(r"[$€£,%()]", v))
        if styled:
            parts.append(f"{styled} written with $ , % or ( )")
        if len(numbers) < len(filled):
            parts.append(f"{len(filled) - len(numbers)} not numbers")
    else:
        kind = "text"
        counts = Counter(str(v) for v in filled)
        parts.append(f"{len(counts)} distinct")
        squashed = Counter(v.strip().lower() for v in counts)
        variants = sum(1 for k in squashed if sum(1 for v in counts if v.strip().lower() == k) > 1)
        if variants:
            parts.append(f"{variants} value(s) differ only by case or spaces")
        if not personal and len(counts) <= MAX_TEXT_VALUES:
            parts.append("values: " + ", ".join(f"{v!r} x{c}" for v, c in counts.most_common()))
    if personal:
        parts.append("LOOKS PERSONAL: values not shown; keep it off the page unless the brief needs it")
    if n_blank:
        parts.append(f"{n_blank} blank")
    return f"  {name} [{kind}]: " + "; ".join(parts)


def profile(name, header, rows):
    width = len(header)
    rows = [list(r) + [None] * (width - len(r)) for r in rows]
    dupes = len(rows) - len({tuple(map(str, r)) for r in rows})
    print(f"\n{name}: {len(rows):,} rows, {width} columns" + (f", {dupes} exact duplicate rows" if dupes else ""))
    period_cols = [c for c in header if as_date(c)]
    if len(period_cols) >= 3:
        print(f"  Wide layout: {len(period_cols)} columns are periods ({period_cols[0]} to {period_cols[-1]}). "
              "Turn them into rows (one row per period) in the data step.")
    for i, col in enumerate(header):
        print(describe(str(col), [r[i] for r in rows]))


def main():
    if len(sys.argv) < 2:
        print(__doc__.strip().splitlines()[2])
        return 2
    for arg in sys.argv[1:]:
        path = Path(arg)
        suffix = path.suffix.lower()
        reader = {".csv": read_csv, ".tsv": read_csv, ".txt": read_csv, ".json": read_json, ".xlsx": read_xlsx,
                  ".xlsm": read_xlsx}.get(suffix)
        if not reader:
            print(f"{path.name}: can't read {suffix or 'this'} files; save it as CSV or .xlsx")
            continue
        for table in reader(path):
            profile(*table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
