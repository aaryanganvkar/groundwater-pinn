export function buildPanel(meta, st, handlers) {
  const panel = document.getElementById('panel');
  panel.innerHTML = '';

  const radiusWrap = el('div', 'control');
  const radiusLabel = el('label', 'control-label');
  radiusLabel.setAttribute('for', 'radius');
  radiusLabel.textContent = 'Radius';
  const radiusOut = el('span', 'control-value');
  radiusOut.id = 'radius-out';
  const radius = el('input', 'slider');
  radius.type = 'range'; radius.id = 'radius';
  radius.min = '1'; radius.max = '20'; radius.step = '1'; radius.value = String(st.radius);
  const radiusMeta = el('div', 'control-meta');
  radiusMeta.id = 'radius-meta';
  radiusWrap.append(radiusLabel, radiusOut, radius, radiusMeta);

  const monthWrap = el('div', 'control');
  const monthLabel = el('label', 'control-label');
  monthLabel.setAttribute('for', 'month');
  monthLabel.textContent = 'Month';
  const monthOut = el('span', 'control-value');
  monthOut.id = 'month-out';
  const monthBadge = el('span', 'badge');
  monthBadge.id = 'month-badge';
  const month = el('input', 'slider');
  month.type = 'range'; month.id = 'month';
  month.min = '0'; month.max = String(meta.months.length - 1); month.step = '1';
  month.value = String(Math.max(0, meta.months.findIndex(mm => mm.month === st.month)));
  const monthSelect = el('select', 'select');
  monthSelect.id = 'month-select';
  for (const mm of meta.months) {
    const o = document.createElement('option');
    o.value = mm.month; o.textContent = mm.month;
    if (mm.month === st.month) o.selected = true;
    monthSelect.appendChild(o);
  }
  monthWrap.append(monthLabel, monthOut, monthBadge, month, monthSelect);

  // raw toggle
  const rawWrap = el('div', 'control');
  const rawLabel = el('label', 'control-label');
  rawLabel.setAttribute('for', 'raw');
  rawLabel.textContent = 'Raw 1 km cells';
  const raw = el('input', 'toggle');
  raw.type = 'checkbox'; raw.id = 'raw';
  rawWrap.append(rawLabel, raw);

  // legend
  const legend = el('div', 'legend');
  legend.id = 'legend';
  legend.innerHTML = '<div class="legend-title">Depth to water (m)</div>' +
    '<div class="legend-bar"></div>' +
    '<div class="legend-labels"><span>0 (shallow)</span><span>55 (deep)</span></div>' +
    '<div class="legend-note">darker blue = shallower water</div>';

  // results cards
  const cards = el('div', 'cards');
  cards.id = 'cards';
  cards.innerHTML = '<div class="card" id="card-mean">mean –</div>' +
    '<div class="card" id="card-minmax">min – / max –</div>' +
    '<div class="card" id="card-range">calibrated 90% range ± –</div>' +
    '<div class="card" id="card-zones">zones –</div>' +
    '<div class="card" id="card-cells">cells –</div>' +
    '<div class="card" id="card-month">month –</div>' +
    '<div class="card" id="card-nodata" style="display:none"></div>' +
    '<div class="card accuracy" id="card-accuracy"></div>';

  // About
  const aboutBtn = el('button', 'about-btn');
  aboutBtn.id = 'about-btn';
  aboutBtn.textContent = 'About';
  const aboutPanel = el('div', 'about-panel');
  aboutPanel.id = 'about-panel';
  aboutPanel.style.display = 'none';
  const disclaimers = (meta.disclaimers || []).map(d => '<li>' + d + '</li>').join('');
  aboutPanel.innerHTML = '<h3>About this map</h3>' +
    '<p>Model version: ' + meta.model_version + '</p>' +
    '<ul>' + disclaimers + '</ul>' +
    '<p class="attrib">Data: model output (forecast-v1). Map tiles &copy; OpenStreetMap contributors.</p>';
  aboutBtn.addEventListener('click', () => {
    aboutPanel.style.display = aboutPanel.style.display === 'none' ? 'block' : 'none';
  });

  // hidden summary kept for backward-compat with stage 3 tests
  const summary = el('pre', 'summary');
  summary.id = 'summary';
  summary.style.display = 'none';
  summary.textContent = 'Click inside the study area.';

  panel.append(radiusWrap, monthWrap, rawWrap, legend, cards, summary, aboutBtn, aboutPanel);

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
      const acc = document.getElementById('card-accuracy');
      acc.textContent = 'Typical error: about 9 m at places without a well, about 10 m for forecasts. Model estimate, not measured data.';
      // mirror into hidden summary for stage 3 back-compat
      summary.textContent = 'mean ' + s.mean_depth.toFixed(2) + ' m, min ' + s.min_depth.toFixed(2) + ', max ' + s.max_depth.toFixed(2) + ', range90 ± ' + s.mean_range90.toFixed(2) + ', zones ' + zones + ', cells ' + s.inside_count;
    },
    syncFromState() {
      radius.value = String(st.radius);
      month.value = String(Math.max(0, meta.months.findIndex(mm => mm.month === st.month)));
      refreshRadiusUI();
      refreshMonthUI();
    },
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