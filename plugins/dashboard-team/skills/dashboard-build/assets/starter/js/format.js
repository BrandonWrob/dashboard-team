// Every number and date shown on the page is formatted here.
const LOCALE = 'en-US';
const CURRENCY = 'USD';
const MISSING = '–';

const isMissing = (v) => v === null || v === undefined || Number.isNaN(v);

export function number(v, { short = false } = {}) {
  if (isMissing(v)) return MISSING;
  return new Intl.NumberFormat(LOCALE, short
    ? { notation: 'compact', maximumFractionDigits: 1 }
    : { maximumFractionDigits: 0 }).format(v);
}

export function currency(v, { short = false } = {}) {
  if (isMissing(v)) return MISSING;
  return new Intl.NumberFormat(LOCALE, {
    style: 'currency',
    currency: CURRENCY,
    ...(short ? { notation: 'compact', maximumFractionDigits: 1 } : { maximumFractionDigits: 0 }),
  }).format(v);
}

export function percent(v, { decimals = 1 } = {}) {
  if (isMissing(v)) return MISSING;
  return new Intl.NumberFormat(LOCALE, {
    style: 'percent',
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(v);
}

export function date(d, { style = 'text' } = {}) {
  if (!(d instanceof Date) || Number.isNaN(d.getTime())) return MISSING;
  const options = style === 'axis'
    ? { month: 'short', day: 'numeric' }
    : { day: 'numeric', month: 'short', year: 'numeric' };
  return new Intl.DateTimeFormat(LOCALE, { ...options, timeZone: 'UTC' }).format(d);
}

// Relative change from previous to current, e.g. 0.042 for +4.2%. Null when there is no baseline.
export function change(current, previous) {
  if (isMissing(current) || isMissing(previous) || previous === 0) return null;
  return (current - previous) / Math.abs(previous);
}
