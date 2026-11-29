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

  const summary = el('pre', 'summary');
  summary.id = 'summary';
  summary.textContent = 'Click inside the study area.';

  panel.append(radiusWrap, monthWrap, summary);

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

  return {
    setSummary(text) { summary.textContent = text; },
    setCellCount(n) { radiusMeta.textContent = 'diameter ' + (st.radius * 2) + ' km, ' + n + ' model cells'; },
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