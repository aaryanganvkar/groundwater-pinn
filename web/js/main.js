import { createMap, loadStudyArea, pointInStudy, createState, placeMarkerAndCircle, clearMarkerAndCircle, updateHash, fetchCircle, parseHash } from './map.js';
import { buildPanel } from './panel.js';
import { createHeatmap } from './heatmap.js';

let toastTimer = null;
function toast(msg) {
  let t = document.getElementById('toast');
  if (!t) { t = document.createElement('div'); t.id = 'toast'; document.body.appendChild(t); }
  t.textContent = msg;
  t.classList.add('show');
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 3500);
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

  const heat = createHeatmap(map, proj4);
  window.__heat = heat;

  const debounced = debounce(() => doFetch(), 300);

  const panel = buildPanel(meta, st, {
    onRadius() { placeMarkerAndCircle(map, st, st.lat, st.lon, st.radius); updateHash(st); debounced(); },
    onMonth() { updateHash(st); debounced(); },
    onRaw(v) { heat.setRaw(v); if (st.summary) redrawHeat(); },
  });
  window.__panel = panel;

  function redrawHeat() {
    if (!st.summary) return;
    heat.draw(st.summary, st.lat, st.lon, st.radius);
  }

  function doFetch() {
    if (!st.marker) return; // no point yet
    if (st.controller) st.controller.abort();
    st.controller = new AbortController();
    const my = st.controller;
    fetchCircle(st, my.signal).then(d => {
      if (my.signal.aborted) return;
      st.summary = d;
      panel.setCards(d);
      panel.setCellCount(d.summary.inside_count);
      redrawHeat();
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