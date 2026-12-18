/* Small helpers around Chart.js. Every function needs a <canvas id="..."> element. */
const PALETTE = ["#4f46e5", "#14b8a6", "#f59e0b", "#7c3aed", "#f97316", "#06b6d4", "#64748b"];

function emptyNote(id) {
  const c = document.getElementById(id);
  if (!c) return true;
  const p = c.parentElement;
  p.innerHTML = '<div class="text-muted small d-flex h-100 align-items-center justify-content-center">No data available yet.</div>';
  return true;
}

function barChart(id, labels, values, label, color) {
  const el = document.getElementById(id);
  if (!el) return;
  if (!labels || !labels.length) return emptyNote(id);
  new Chart(el, {
    type: "bar",
    data: { labels, datasets: [{ label, data: values, backgroundColor: color || PALETTE[0], borderRadius: 6 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } },
               scales: { y: { beginAtZero: true } } }
  });
}

function lineChart(id, labels, datasets, yMax) {
  const el = document.getElementById(id);
  if (!el) return;
  if (!labels || !labels.length) return emptyNote(id);
  new Chart(el, {
    type: "line",
    data: { labels, datasets: datasets.map((d, i) => ({
      label: d.label, data: d.data, borderColor: PALETTE[i], backgroundColor: PALETTE[i],
      tension: 0.3, spanGaps: true })) },
    options: { responsive: true, maintainAspectRatio: false,
               scales: { y: { beginAtZero: true, max: yMax || undefined } } }
  });
}

function doughnutChart(id, labels, values) {
  const el = document.getElementById(id);
  if (!el) return;
  if (!values || !values.some(v => v > 0)) return emptyNote(id);
  new Chart(el, {
    type: "doughnut",
    data: { labels, datasets: [{ data: values, backgroundColor: ["#14b8a6", "#4f46e5", "#06b6d4", "#f59e0b", "#f97316"] }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: "bottom" } } }
  });
}

function scatterChart(id, points, label, xLabel, yLabel) {
  const el = document.getElementById(id);
  if (!el) return;
  if (!points || !points.length) return emptyNote(id);
  new Chart(el, {
    type: "scatter",
    data: { datasets: [{ label, data: points, backgroundColor: PALETTE[0] }] },
    options: { responsive: true, maintainAspectRatio: false,
               scales: { x: { title: { display: true, text: xLabel } }, y: { title: { display: true, text: yLabel } } } }
  });
}
