import { createChart } from './chart.js';

export function buildPanel(meta, st, handlers) {
  const panel = document.getElementById('panel');
  // preserve loading/error/about nodes that live in index.html
  const loading = document.getElementById('loading');
  const error = document.getElementById('error');
  const errorText = document.getElementById('error-text');
  const retryBtn = document.getElementById('retry-btn');
  const aboutPanel = document.getElementById('about-panel');
  // remove any previously-built dynamic nodes
  Array.from(panel.querySelectorAll('.dynamic')).forEach(n => n.remove());

  const radiusWrap = el('div', 'control dynamic');
  const radiusLabel = el('label', 'control-label');
  radiusLabel.setAttribute('for', 'radius');
  radiusLabel.textContent = 'Radius';
  const radiusOut = el('span', 'control-value');
  radiusOut.id = 'radius-out';
  const radius = el('input', 'slider dynamic');
  radius.type = 'range'; radius.id = 'radius';
  radius.min = '1'; radius.max = '20'; radius.step = '1'; radius.value = String(st.radius);
  radius.setAttribute('aria-label', 'Radius in kilometres');
  const radiusMeta = el('div', 'control-meta dynamic');
  radiusMeta.id = 'radius-meta';
  radiusWrap.append(radiusLabel, radiusOut, radius, radiusMeta);

  const monthWrap = el('div', 'control dynamic');
  const monthLabel = el('label', 'control-label');
  monthLabel.setAttribute('for', 'month');
  monthLabel.textContent = 'Month';
  const monthOut = el('span', 'control-value');
  monthOut.id = 'month-out';
  const monthBadge = el('span', 'badge dynamic');
  monthBadge.id = 'month-badge';
  const month = el('input', 'slider dynamic');
  month.type = 'range'; month.id = 'month';
  month.min = '0'; month.max = String(meta.months.length - 1); month.step = '1';
  month.value = String(Math.max(0, meta.months.findIndex(mm => mm.month === st.month)));
  month.setAttribute('aria-label', 'Month index');
  const monthSelect = el('select', 'select dynamic');
  monthSelect.id = 'month-select';
  monthSelect.setAttribute('aria-label', 'Month');
  for (const mm of meta.months) {
    const o = document.createElement('option');
    o.value = mm.month; o.textContent = mm.month;
    if (mm.month === st.month) o.selected = true;
    monthSelect.appendChild(o);
  }
  monthWrap.append(monthLabel, monthOut, monthBadge, month, monthSelect);

  const rawWrap = el('div', 'control dynamic');
  const rawLabel = el('label', 'control-label');
  rawLabel.setAttribute('for', 'raw');
  rawLabel.textContent = 'Raw 1 km cells';
  const raw = el('input', 'toggle dynamic');
  raw.type = 'checkbox'; raw.id = 'raw';
  raw.setAttribute('aria-label', 'Show raw 1 km cells');
  rawWrap.append(rawLabel, raw);

  const legend = el('div', 'legend dynamic');
  legend.id = 'legend';
  legend.innerHTML = '<div class="legend-title">Depth to water (m)</div>' +
    '<div class="legend-bar"></div>' +
    '<div class="legend-labels"><span>0 (shallow)</span><span>55 (deep)</span></div>' +
    '<div class="legend-note">darker blue = shallower water</div>';

  const cards = el('div', 'cards dynamic');
  cards.id = 'cards';
  cards.innerHTML = '<div class="card" id="card-mean">mean –</div>' +
    '<div class="card" id="card-minmax">min – / max –</div>' +
    '<div class="card" id="card-range">calibrated 90% range ± –</div>' +
    '<div class="card" id="card-zones">zones –</div>' +
    '<div class="card" id="card-cells">cells –</div>' +
    '<div class="card" id="card-month">month –</div>' +
    '<div class="card" id="card-nodata" style="display:none"></div>' +
    '<div class="card accuracy" id="card-accuracy"></div>';

  const chartWrap = el('div', 'chart-wrap dynamic');
  chartWrap.innerHTML = '<canvas id="chart" aria-label="Time series of mean depth"></canvas>';
  let chart = null;

  const layerToggles = el('div', 'layer-toggles dynamic');
  layerToggles.innerHTML =
    '<label><input type="checkbox" class="toggle" id="layer-districts"> districts</label>' +
    '<label><input type="checkbox" class="toggle" id="layer-zones"> zones</label>' +
    '<label><input type="checkbox" class="toggle" id="layer-wells"> wells</label>';

  const btnRow = el('div', 'btn-row dynamic');
  const shareBtn = el('button', 'action-btn');
  shareBtn.id = 'share-btn'; shareBtn.textContent = 'Share link';
  shareBtn.setAttribute('aria-label', 'Copy share link');
  const csvBtn = el('button', 'action-btn');
  csvBtn.id = 'csv-btn'; csvBtn.textContent = 'Download CSV';
  csvBtn.setAttribute('aria-label', 'Download cell values as CSV');
  btnRow.append(shareBtn, csvBtn);

  const summary = el('pre', 'summary dynamic');
  summary.id = 'summary';
  summary.style.display = 'none';
  summary.textContent = 'Click inside the study area.';

  // insert dynamic nodes before loading/error/about (which stay at top)
  panel.insertBefore(radiusWrap, loading);
  panel.insertBefore(monthWrap, loading);
  panel.insertBefore(rawWrap, loading);
  panel.insertBefore(legend, loading);
  panel.insertBefore(cards, loading);
  panel.insertBefore(chartWrap, loading);
  panel.insertBefore(layerToggles, loading);
  panel.insertBefore(btnRow, loading);
  panel.insertBefore(summary, loading);

  // About panel content
  const disclaimers = (meta.disclaimers || []).map(d => '<li>' + d + '</li>').join('');
  aboutPanel.innerHTML = '<h3>About this map</h3>' +
    '<p>Model version: ' + meta.model_version + '</p>' +
    '<ul>' + disclaimers + '</ul>' +
    '<p class="attrib">Data: model output (forecast-v1). Map tiles &copy; OpenStreetMap contributors.</p>';

  function refreshRadiusUI() {
    radiusOut.textContent = st.radius + ' km';
    radiusMeta.textContent = 'diameter ' + (st.radius * 2) + ' km';
  }
  function refreshMonthUI() {
    const m = meta.months[parseInt(month.value, 10)].month;
    monthOut.textContent = m;
    monthSelect.value = m;
    const kind = kindOf(meta, m);
    monthBadge.textContent = kind === 'forecast' ? 'Forecast' : 'Model estimate';
    monthBadge.className = 'badge ' + kind;
  }
  refreshRadiusUI();
  refreshMonthUI();

  radius.addEventListener('input', () => {
    st.radius = parseInt(radius.value, 10);
    refreshRadiusUI();
    handlers.onRadius();
  });
  month.addEventListener('input', () => {
    st.month = meta.months[parseInt(month.value, 10)].month;
    refreshMonthUI();
    handlers.onMonth();
  });
  monthSelect.addEventListener('change', () => {
    st.month = monthSelect.value;
    month.value = String(meta.months.findIndex(mm => mm.month === st.month));
    refreshMonthUI();
    handlers.onMonth();
  });
  raw.addEventListener('change', () => { handlers.onRaw(raw.checked); });

  document.getElementById('layer-districts').addEventListener('change', e => handlers.onLayer('districts', e.target.checked));
  document.getElementById('layer-zones').addEventListener('change', e => handlers.onLayer('zones', e.target.checked));
  document.getElementById('layer-wells').addEventListener('change', e => handlers.onLayer('wells', e.target.checked));

  shareBtn.addEventListener('click', () => handlers.onShare());
  csvBtn.addEventListener('click', () => handlers.onCsv());
  retryBtn.addEventListener('click', () => handlers.onRetry());

  function ensureChart() {
    if (chart) return chart;
    chart = createChart(document.getElementById('chart'), meta.months, (m) => {
      st.month = m;
      month.value = String(meta.months.findIndex(mm => mm.month === m));
      refreshMonthUI();
      handlers.onMonth();
    });
    return chart;
  }

  return {
    setSummary(text) { summary.textContent = text; },
    setCellCount(n) { radiusMeta.textContent = 'diameter ' + (st.radius * 2) + ' km, ' + n + ' model cells'; },
    setCards(d) {
      const s = d.summary;
      document.getElementById('card-mean').textContent = 'mean ' + s.mean_depth.toFixed(2) + ' m';
      document.getElementById('card-minmax').textContent = 'min ' + s.min_depth.toFixed(2) + ' / max ' + s.max_depth.toFixed(2) + ' m';
      document.getElementById('card-range').textContent = 'calibrated 90% range ± ' + s.mean_range90.toFixed(2) + ' m';
      const zones = (s.zones && s.zones.length) ? s.zones.join(', ') : 'none';
      document.getElementById('card-zones').textContent = 'zones ' + zones;
      document.getElementById('card-cells').textContent = 'cells used ' + s.inside_count;
      document.getElementById('card-month').textContent = 'month ' + s.month + ' (' + s.kind + ')';
      const nd = document.getElementById('card-nodata');
      if (s.no_data_share > 0) {
        nd.style.display = 'block';
        nd.textContent = 'no model data over ' + (s.no_data_share * 100).toFixed(0) + '% of the circle';
      } else {
        nd.style.display = 'none';
      }
      document.getElementById('card-accuracy').textContent = 'Typical error: about 9 m at places without a well, about 10 m for forecasts. Model estimate, not measured data.';
      summary.textContent = 'mean ' + s.mean_depth.toFixed(2) + ' m, min ' + s.min_depth.toFixed(2) + ', max ' + s.max_depth.toFixed(2) + ', range90 ± ' + s.mean_range90.toFixed(2) + ', zones ' + zones + ', cells ' + s.inside_count;
    },
    setSeries(series) {
      const c = ensureChart();
      c.update(series);
      c.setMonth(st.month);
    },
    syncFromState() {
      radius.value = String(st.radius);
      month.value = String(Math.max(0, meta.months.findIndex(mm => mm.month === st.month)));
      refreshRadiusUI();
      refreshMonthUI();
      if (chart) chart.setMonth(st.month);
    },
    showLoading() { loading.style.display = 'block'; error.style.display = 'none'; },
    hideLoading() { loading.style.display = 'none'; },
    showError(msg) { loading.style.display = 'none'; error.style.display = 'block'; errorText.textContent = msg; },
    hideError() { error.style.display = 'none'; },
  };
}

function kindOf(meta, m) {
  for (const mm of meta.months) { if (mm.month === m) return mm.kind; }
  return 'estimate';
}

function el(tag, cls) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  return e;
}