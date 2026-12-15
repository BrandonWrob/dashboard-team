// Starts the page: loads data, wires the filters, renders every panel on this page.
import * as fmt from './format.js';
import { loadCsv, cleanSales, latestDate } from './data.js';
import * as panels from './panels.js';

const CONFIG = {
  dataUrl: 'data/sample.csv',
  isSampleData: true, // set to false once real data is connected
  staleAfterDays: 2, // from the brief: data refreshes daily
};

const PANELS = [
  ['k1-body', panels.renderK1Revenue],
  ['k2-body', panels.renderK2Orders],
  ['k3-body', panels.renderK3AverageOrderValue],
  ['c1-body', panels.renderC1RevenuePerWeek],
  ['c2-body', panels.renderC2RevenueByWeekday],
  ['t1-body', panels.renderT1WeeklySummary],
].filter(([bodyId]) => document.getElementById(bodyId)); // on a multi-page dashboard, only this page's panels

const regionSelect = document.getElementById('filter-region');

// Every filter is a <select name="..."> and keeps its value in the URL (?region=West),
// so a link reopens the same view and the review can open each value.
const filters = [...document.querySelectorAll('select[name]')];

function readFiltersFromUrl() {
  const params = new URLSearchParams(location.search);
  for (const select of filters) {
    const value = params.get(select.name);
    if (value !== null && [...select.options].some((o) => o.value === value)) select.value = value;
  }
}

function writeFiltersToUrl() {
  const params = new URLSearchParams();
  for (const select of filters) if (select.value) params.set(select.name, select.value);
  const query = params.toString();
  history.replaceState(null, '', query ? `?${query}` : location.pathname);
}

function renderAll(records) {
  const region = regionSelect.value;
  const rows = region ? records.filter((r) => r.region === region) : records;
  const end = latestDate(records);
  for (const [bodyId, render] of PANELS) {
    try {
      render(rows, end);
    } catch (err) {
      console.error(`${bodyId} failed to render`, err);
      panels.showState(bodyId, 'Couldn’t show this panel.');
    }
  }
}

function showHeader(records, dropped) {
  const end = latestDate(records);
  document.getElementById('as-of').textContent = `Data as of ${fmt.date(end)}`;
  const notes = [];
  if (CONFIG.isSampleData) notes.push('Sample data');
  else if ((Date.now() - end.getTime()) / 86400000 > CONFIG.staleAfterDays) notes.push('Data may be out of date');
  if (dropped) notes.push(`${fmt.number(dropped)} rows skipped (unreadable date)`);
  document.getElementById('data-note').textContent = notes.join(' · ');
}

function fillRegionFilter(records) {
  const regions = [...new Set(records.map((r) => r.region))].sort();
  for (const region of regions) regionSelect.add(new Option(region, region));
}

async function start() {
  for (const [bodyId] of PANELS) panels.showState(bodyId, 'Loading…');
  try {
    const { records, dropped } = cleanSales(await loadCsv(CONFIG.dataUrl));
    if (!records.length) {
      document.getElementById('as-of').textContent = 'No data';
      for (const [bodyId] of PANELS) panels.showState(bodyId, 'No data in the file');
      return;
    }
    showHeader(records, dropped);
    fillRegionFilter(records);
    readFiltersFromUrl();
    for (const select of filters) {
      select.addEventListener('change', () => {
        writeFiltersToUrl();
        renderAll(records);
      });
    }
    renderAll(records);
  } catch (err) {
    console.error('Could not load data', err);
    document.getElementById('as-of').textContent = 'Data unavailable';
    for (const [bodyId] of PANELS) panels.showState(bodyId, `Couldn’t load data: ${err.message}`);
  }
}

start();
