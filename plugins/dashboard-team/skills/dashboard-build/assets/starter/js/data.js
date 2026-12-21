// Loading, cleaning and aggregating data. No DOM code here.

const DAY_MS = 24 * 60 * 60 * 1000;

// Loads data/dashboard.json, which scripts/build_data.py writes from the raw export.
// The rows are already clean; this only turns date strings into dates.
export async function loadDashboard(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url} returned ${response.status}`);
  const { meta, rows } = await response.json();
  return {
    meta: { ...meta, asOf: new Date(`${meta.asOf}T00:00:00Z`) },
    records: rows.map((r) => ({ ...r, date: new Date(`${r.date}T00:00:00Z`) })),
  };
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
