import { createMap, loadStudyArea, pointInStudy, createState, placeMarkerAndCircle, clearMarkerAndCircle, updateHash, fetchCircle, parseHash } from './map.js';
import { buildPanel } from './panel.js';

let toastTimer = null;
function toast(msg) {
  let t = document.getElementById('toast');
  if (!t) { t = document.createElement('div'); t.id = 'toast'; document.body.appendChild(t); }
  t.textContent = msg;
  t.classList.add('show');
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 3500);
}

function summaryText(d) {
  const s = d.summary;
  const zones = (s.zones && s.zones.length) ? s.zones.join(', ') : 'none';
  return [
    'month ' + s.month + ' (' + s.kind + ')',
    'mean ' + s.mean_depth.toFixed(2) + ' m',
    'min  ' + s.min_depth.toFixed(2) + ' m',
    'max  ' + s.max_depth.toFixed(2) + ' m',
    'range90 +/- ' + s.mean_range90.toFixed(2) + ' m',
    'zones ' + zones,
    'cells ' + s.inside_count,
    'no-data share ' + (s.no_data_share * 100).toFixed(0) + '%',
  ].join('\n');
}

async function main() {
  const map = createMap();
  window.map = map;
  const { geo } = await loadStudyArea(map);
  window.studyGeo = geo;

  const st = createState();
  window.__state = st;

  const meta = await (await fetch('/api/meta')).json();
  window.__meta = meta;

  const debounced = debounce(() => doFetch(), 300);

  const panel = buildPanel(meta, st, {
    onRadius() { placeMarkerAndCircle(map, st, st.lat, st.lon, st.radius); updateHash(st); debounced(); },
    onMonth() { updateHash(st); debounced(); },
  });
  window.__panel = panel;

  function doFetch() {
    if (st.controller) st.controller.abort();
    st.controller = new AbortController();
    const my = st.controller;
    fetchCircle(st, my.signal).then(d => {
      if (my.signal.aborted) return;
      st.summary = d;
      panel.setSummary(summaryText(d));
      panel.setCellCount(d.summary.inside_count);
    }).catch(e => {
      if (my.signal.aborted) return;
      toast(e.message || 'request failed');
    });
  }
  window.__doFetch = doFetch;

  map.on('click', (e) => {
    const lat = e.latlng.lat, lon = e.latlng.lng;
    if (!pointInStudy(lat, lon, geo)) {
      toast('Outside the study area');
      return;
    }
    placeMarkerAndCircle(map, st, lat, lon, st.radius);
    updateHash(st);
    doFetch();
  });

  const h = parseHash(location.hash);
  if (h.lat !== undefined && h.lon !== undefined) {
    st.lat = h.lat; st.lon = h.lon;
    if (h.radius !== undefined) st.radius = h.radius;
    if (h.month !== undefined) st.month = h.month;
    placeMarkerAndCircle(map, st, st.lat, st.lon, st.radius);
    panel.syncFromState();
    updateHash(st);
    doFetch();
  }
}

function debounce(fn, ms) {
  let t = null;
  return function () { if (t) clearTimeout(t); t = setTimeout(fn, ms); };
}

main().catch(e => { console.error(e); });