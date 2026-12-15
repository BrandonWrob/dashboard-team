// Shared chart styling. Every chart is created through lineChart or barChart so they all match.
/* global Chart */

const css = getComputedStyle(document.documentElement);
export const token = (name) => css.getPropertyValue(name).trim();

export const SERIES = [1, 2, 3, 4, 5, 6].map((i) => token(`--series-${i}`));

const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
Chart.defaults.font.family = token('--font-sans');
Chart.defaults.font.size = 12;
Chart.defaults.color = token('--text-muted');
Chart.defaults.animation = reduceMotion ? false : { duration: 300 };
Chart.defaults.maintainAspectRatio = false;
Chart.defaults.plugins.tooltip.backgroundColor = token('--text');
Chart.defaults.plugins.tooltip.padding = 8;
Chart.defaults.plugins.tooltip.displayColors = false;

const charts = new Map();

// Replaces the panel body with a canvas and draws a chart in it. Redrawing a panel destroys its old chart.
function draw(body, { label, main = false, config }) {
  charts.get(body.id)?.destroy();
  body.replaceChildren();
  const wrap = document.createElement('div');
  wrap.className = main ? 'chart chart-main' : 'chart';
  const canvas = document.createElement('canvas');
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', label);
  canvas.dataset.points = config.data.labels.length; // lets the review spot a chart a filter has cut to one point
  wrap.append(canvas);
  body.append(wrap);
  charts.set(body.id, new Chart(canvas, config));
}

export function clearChart(body) {
  charts.get(body.id)?.destroy();
  charts.delete(body.id);
}

function valueAxis(formatTick) {
  return {
    beginAtZero: true,
    border: { display: false },
    grid: { color: token('--gridline') },
    ticks: { maxTicksLimit: 6, callback: (v) => formatTick(v) },
  };
}

const categoryAxis = { border: { display: false }, grid: { display: false }, ticks: { maxRotation: 0, autoSkipPadding: 12 } };

// series: [{ name, values }]. One series gets the accent; more series take palette colors in order.
export function lineChart(body, { label, labels, series, formatValue, formatTick = formatValue, main = false }) {
  draw(body, {
    label,
    main,
    config: {
      type: 'line',
      data: {
        labels,
        datasets: series.map((s, i) => ({
          label: s.name,
          data: s.values,
          borderColor: SERIES[i],
          backgroundColor: SERIES[i],
          borderWidth: 2,
          pointRadius: 0,
          pointHoverRadius: 4,
          tension: 0,
        })),
      },
      options: {
        interaction: { mode: 'index', intersect: false },
        scales: { x: categoryAxis, y: valueAxis(formatTick) },
        plugins: {
          legend: { display: series.length > 1, align: 'start', labels: { boxWidth: 12, boxHeight: 2 } },
          tooltip: { callbacks: { label: (ctx) => `${series.length > 1 ? `${ctx.dataset.label}: ` : ''}${formatValue(ctx.parsed.y)}` } },
        },
      },
    },
  });
}

// Horizontal bars, sorted by the caller. `highlight` is the index of a bar to emphasise; the rest go gray.
export function barChart(body, { label, labels, values, formatValue, formatTick = formatValue, highlight = null, main = false }) {
  const colors = values.map((_, i) => (highlight === null || i === highlight ? token('--accent') : token('--series-muted')));
  draw(body, {
    label,
    main,
    config: {
      type: 'bar',
      data: { labels, datasets: [{ data: values, backgroundColor: colors, borderRadius: 2, maxBarThickness: 28 }] },
      options: {
        indexAxis: 'y',
        scales: { x: valueAxis(formatTick), y: categoryAxis },
        plugins: {
          legend: { display: false },
          tooltip: { callbacks: { label: (ctx) => formatValue(ctx.parsed.x) } },
        },
      },
    },
  });
}
