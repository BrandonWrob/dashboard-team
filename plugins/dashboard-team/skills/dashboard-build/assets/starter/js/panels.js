// One render function per brief item. Each one draws its own panel, including empty and error states.
import * as fmt from './format.js';
import { sum, inWindow, groupSum, weekStart } from './data.js';
import { lineChart, barChart, clearChart } from './charts.js';

const body = (id) => document.getElementById(id);

export function showState(bodyId, message) {
  const el = body(bodyId);
  clearChart(el);
  const p = document.createElement('p');
  p.className = 'state';
  p.textContent = message;
  el.replaceChildren(p);
}

// KPI tile: value plus a comparison line. `higherIsBetter` decides whether a rise is shown as good or bad.
function kpi(bodyId, { value, previous, formatValue, comparedWith, higherIsBetter = true }) {
  const el = body(bodyId);
  const valueEl = document.createElement('p');
  valueEl.className = 'kpi-value';
  valueEl.textContent = formatValue(value);
  el.replaceChildren(valueEl);

  const delta = fmt.change(value, previous);
  if (delta === null) return;
  const line = document.createElement('p');
  line.className = 'kpi-change';
  const mark = document.createElement('span');
  const up = delta >= 0;
  mark.className = up === higherIsBetter ? 'good' : 'bad';
  mark.textContent = `${up ? '▲' : '▼'} ${fmt.percent(Math.abs(delta))}`;
  line.append(mark, ` vs ${comparedWith}`);
  el.append(line);
}

function last30(rows, end) {
  return { current: inWindow(rows, end, 30), previous: inWindow(rows, end, 30, 30) };
}

export function renderK1Revenue(rows, end) {
  const { current, previous } = last30(rows, end);
  if (!current.length) return showState('k1-body', 'No data for this filter');
  kpi('k1-body', {
    value: sum(current, 'revenue'),
    previous: sum(previous, 'revenue'),
    formatValue: (v) => fmt.currency(v, { short: true }),
    comparedWith: 'previous 30 days',
  });
}

export function renderK2Orders(rows, end) {
  const { current, previous } = last30(rows, end);
  if (!current.length) return showState('k2-body', 'No data for this filter');
  kpi('k2-body', {
    value: sum(current, 'orders'),
    previous: sum(previous, 'orders'),
    formatValue: (v) => fmt.number(v, { short: true }),
    comparedWith: 'previous 30 days',
  });
}

export function renderK3AverageOrderValue(rows, end) {
  const { current, previous } = last30(rows, end);
  const aov = (r) => (sum(r, 'orders') ? sum(r, 'revenue') / sum(r, 'orders') : null);
  if (!current.length) return showState('k3-body', 'No data for this filter');
  kpi('k3-body', {
    value: aov(current),
    previous: aov(previous),
    formatValue: (v) => fmt.currency(v),
    comparedWith: 'previous 30 days',
  });
}

// Weekly totals for complete weeks only: a part-week at either end would look like a sudden drop.
function completeWeeks(rows, end) {
  const SIX_DAYS_MS = 6 * 24 * 60 * 60 * 1000;
  const start = rows.reduce((min, r) => (r.date < min ? r.date : min), end);
  return groupSum(rows, (r) => weekStart(r.date), ['orders', 'revenue'])
    .filter((w) => w.key >= start.getTime() && w.key + SIX_DAYS_MS <= end.getTime())
    .sort((a, b) => a.key - b.key);
}

export function renderC1RevenuePerWeek(rows, end) {
  const weeks = completeWeeks(rows, end).slice(-26);
  if (!weeks.length) return showState('c1-body', 'No data for this filter');
  const first = weeks[0];
  const last = weeks[weeks.length - 1];
  lineChart(body('c1-body'), {
    label: `Revenue per week, from ${fmt.currency(first.revenue, { short: true })} to ${fmt.currency(last.revenue, { short: true })} over ${weeks.length} weeks`,
    labels: weeks.map((w) => fmt.date(new Date(w.key), { style: 'axis' })),
    series: [{ name: 'Revenue', values: weeks.map((w) => w.revenue) }],
    formatValue: (v) => fmt.currency(v),
    formatTick: (v) => fmt.currency(v, { short: true }),
    main: true,
  });
}

const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

// Average revenue per calendar day for each weekday, over the last 12 weeks (84 days, so each weekday counts 12 times).
export function renderC2RevenueByWeekday(rows, end) {
  const recent = inWindow(rows, end, 84);
  if (!recent.length) return showState('c2-body', 'No data for this filter');
  const days = WEEKDAYS.map((name, i) => {
    const onDay = recent.filter((r) => (r.date.getUTCDay() + 6) % 7 === i);
    const dates = new Set(onDay.map((r) => r.date.getTime())).size;
    return { name, revenue: dates ? sum(onDay, 'revenue') / dates : null };
  });
  const best = days.reduce((top, d, i) => ((d.revenue ?? -Infinity) > (days[top].revenue ?? -Infinity) ? i : top), 0);
  barChart(body('c2-body'), {
    label: `Average daily revenue by day of week, last 12 weeks. Highest: ${days[best].name}, ${fmt.currency(days[best].revenue, { short: true })}`,
    labels: days.map((d) => d.name),
    values: days.map((d) => d.revenue),
    formatValue: (v) => fmt.currency(v),
    formatTick: (v) => fmt.currency(v, { short: true }),
    highlight: best,
  });
}

export function renderT1WeeklySummary(rows, end) {
  const weeks = completeWeeks(rows, end).slice(-12).reverse();
  if (!weeks.length) return showState('t1-body', 'No data for this filter');

  const columns = [
    { label: 'Week starting', value: (w) => fmt.date(new Date(w.key)) },
    { label: 'Orders', value: (w) => fmt.number(w.orders), numeric: true },
    { label: 'Revenue', value: (w) => fmt.currency(w.revenue), numeric: true },
    { label: 'Average order value', value: (w) => fmt.currency(w.orders ? w.revenue / w.orders : null), numeric: true },
  ];

  const table = document.createElement('table');
  const headRow = table.createTHead().insertRow();
  for (const c of columns) {
    const th = document.createElement('th');
    th.scope = 'col';
    th.textContent = c.label;
    if (c.numeric) th.className = 'num';
    headRow.append(th);
  }
  const tbody = table.createTBody();
  for (const w of weeks) {
    const tr = tbody.insertRow();
    for (const c of columns) {
      const td = tr.insertCell();
      td.textContent = c.value(w);
      if (c.numeric) td.className = 'num';
    }
  }
  const wrap = document.createElement('div');
  wrap.className = 'table-wrap';
  wrap.append(table);
  body('t1-body').replaceChildren(wrap);
}
