// Loading, cleaning and aggregating data. No DOM code here.

const DAY_MS = 24 * 60 * 60 * 1000;

export async function loadCsv(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} returned ${response.status}`);
  return parseCsv(await response.text());
}

// Parses CSV with a header row. Handles quoted fields, commas and newlines inside quotes.
export function parseCsv(text) {
  const rows = [];
  let row = [];
  let field = '';
  let inQuotes = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"' && text[i + 1] === '"') { field += '"'; i++; }
      else if (ch === '"') inQuotes = false;
      else field += ch;
    } else if (ch === '"') inQuotes = true;
    else if (ch === ',') { row.push(field); field = ''; }
    else if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') i++;
      row.push(field); field = '';
      if (row.some((cell) => cell !== '')) rows.push(row);
      row = [];
    } else field += ch;
  }
  row.push(field);
  if (row.some((cell) => cell !== '')) rows.push(row);

  const [header, ...body] = rows;
  if (!header) return [];
  const keys = header.map((h) => h.trim());
  return body.map((cells) => Object.fromEntries(keys.map((k, j) => [k, (cells[j] ?? '').trim()])));
}

// Turns raw CSV rows into typed records. Rows with an unreadable date are dropped and counted.
export function cleanSales(rawRows) {
  let dropped = 0;
  const records = [];
  for (const r of rawRows) {
    const date = new Date(`${r.date}T00:00:00Z`);
    if (Number.isNaN(date.getTime())) { dropped++; continue; }
    records.push({
      date,
      region: r.region || 'Unknown',
      orders: toNumber(r.orders),
      revenue: toNumber(r.revenue),
    });
  }
  return { records, dropped };
}

function toNumber(value) {
  if (value === '' || value === undefined) return null;
  const n = Number(String(value).replace(/[$,\s]/g, ''));
  return Number.isNaN(n) ? null : n;
}

export const sum = (rows, key) => rows.reduce((total, r) => total + (r[key] ?? 0), 0);

export function latestDate(rows) {
  return rows.reduce((max, r) => (r.date > max ? r.date : max), new Date(0));
}

// Rows whose date falls in the `days` days ending `offsetDays` before `end` (inclusive).
export function inWindow(rows, end, days, offsetDays = 0) {
  const last = end.getTime() - offsetDays * DAY_MS;
  const first = last - (days - 1) * DAY_MS;
  return rows.filter((r) => r.date.getTime() >= first && r.date.getTime() <= last);
}

// Groups rows by `keyFn` and sums the given numeric fields. Returns [{ key, ...sums }].
export function groupSum(rows, keyFn, fields) {
  const groups = new Map();
  for (const r of rows) {
    const key = keyFn(r);
    const g = groups.get(key) ?? Object.fromEntries([['key', key], ...fields.map((f) => [f, 0])]);
    for (const f of fields) g[f] += r[f] ?? 0;
    groups.set(key, g);
  }
  return [...groups.values()];
}

// Monday of the week containing `date`, in UTC. Used as the week key.
export function weekStart(date) {
  const d = new Date(Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate()));
  d.setUTCDate(d.getUTCDate() - ((d.getUTCDay() + 6) % 7));
  return d.getTime();
}
