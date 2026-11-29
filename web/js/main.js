import { createMap, loadStudyArea, pointInStudy, createState, placeMarkerAndCircle, updateHash, fetchCircle, parseHash } from './map.js';
import { buildPanel } from './panel.js';
import { createHeatmap } from './heatmap.js';
import { createLayers } from './layers.js';
import { downloadCsv, shareLink } from './share.js';
import { getCircle } from './api.js';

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

  const layers = createLayers(map);
  window.__layers = layers;

  const debounced = debounce(() => doFetch(), 300);
  let seriesController = null;

  const panel = buildPanel(meta, st, {
    onRadius() { placeMarkerAndCircle(map, st, st.lat, st.lon, st.radius); updateHash(st); debounced(); },
    onMonth() { updateHash(st); debounced(); fetchSeries(); },
    onRaw(v) { heat.setRaw(v); if (st.summary) redrawHeat(); },
    onLayer(name, on) { layers.toggle(name, on); },
    onShare() { shareLink().then(() => toast('Link copied')).catch(() => toast('Could not copy')); },
    onCsv() {
      if (!st.summary) { toast('No data yet'); return; }
      const n = downloadCsv(st.summary, st.month);
      toast('CSV downloaded: ' + n + ' rows');
    },
    onRetry() { doFetch(); },
  });
  window.__panel = panel;

  document.getElementById('about-btn').addEventListener('click', () => {
    const ap = document.getElementById('about-panel');
    ap.style.display = ap.style.display === 'none' ? 'block' : 'none';
  });

  function redrawHeat() {
    if (!st.summary) return;
    heat.draw(st.summary, st.lat, st.lon, st.radius);
  }

  async function fetchSeries() {
    if (!st.marker) return;
    if (seriesController) seriesController.abort();
    seriesController = new AbortController();
    try {
      const p = new URLSearchParams({ lat: st.lat, lon: st.lon, radius_km: st.radius });
      const r = await fetch('/api/series?' + p.toString(), { signal: seriesController.signal });
      if (!r.ok) return;
      const series = await r.json();
      panel.setSeries(series);
    } catch (e) { /* aborted */ }
  }

  function doFetch() {
    if (!st.marker) return;
    panel.showLoading();
    panel.hideError();
    if (st.controller) st.controller.abort();
    st.controller = new AbortController();
    const my = st.controller;
    fetchCircle(st, my.signal).then(d => {
      if (my.signal.aborted) return;
      st.summary = d;
      panel.hideLoading();
      panel.setCards(d);
      panel.setCellCount(d.summary.inside_count);
      // defer heatmap draw so it never blocks the fetch chain / UI
      setTimeout(redrawHeat, 0);
      fetchSeries();
    }).catch(e => {
      if (my.signal.aborted) return;
      panel.hideLoading();
      panel.showError(e.message || 'request failed');
      toast(e.message || 'request failed');
    });
  }
  window.__doFetch = doFetch;

  map.on('click', (e) => {
    const lat = e.latlng.lat, lon = e.latlng.lng;
    if (!pointInStudy(lat, lon, geo)) {
      toast('Outside the study area — click inside the outlined region');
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