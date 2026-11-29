import { getMeta, getCircle } from './api.js';
import { parseHash, serializeHash, DEFAULTS } from './state.js';

const REGION = { south: 28.814, north: 31.653, west: 74.895, east: 77.592 };
const MARGIN = 0.35;

export function createMap() {
  const map = L.map('map', {
    center: [(REGION.south + REGION.north) / 2, (REGION.west + REGION.east) / 2],
    zoom: 7,
    minZoom: 6,
    maxZoom: 18,
    zoomControl: true,
  });
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 19,
  }).addTo(map);

  const bounds = L.latLngBounds(
    [REGION.south - MARGIN, REGION.west - MARGIN],
    [REGION.north + MARGIN, REGION.east + MARGIN]
  );
  map.setMaxBounds(bounds);
  map.fitBounds(bounds, { animate: false });

  return map;
}

export async function loadStudyArea(map) {
  const r = await fetch('/data/study_area.geojson');
  const geo = await r.json();
  const layer = L.geoJSON(geo, { style: { color: '#A85A25', weight: 2, fill: false } }).addTo(map);
  return { layer, geo };
}

export function pointInStudy(lat, lon, geo) {
  const pt = turf.point([lon, lat]);
  let inside = false;
  for (const f of geo.features) {
    if (turf.booleanPointInPolygon(pt, f)) { inside = true; break; }
  }
  return inside;
}

export function createState() {
  return { lat: DEFAULTS.lat, lon: DEFAULTS.lon, radius: DEFAULTS.radius, month: DEFAULTS.month, marker: null, circle: null, controller: null, summary: null };
}

export function placeMarkerAndCircle(map, st, lat, lon, radiusKm) {
  st.lat = lat; st.lon = lon; st.radius = radiusKm;
  const latlng = [lat, lon];
  if (!st.marker) {
    st.marker = L.marker(latlng, { draggable: false }).addTo(map);
  } else {
    st.marker.setLatLng(latlng);
  }
  if (!st.circle) {
    st.circle = L.circle(latlng, { radius: radiusKm * 1000, color: '#A85A25', weight: 2, fill: false }).addTo(map);
  } else {
    st.circle.setLatLng(latlng);
    st.circle.setRadius(radiusKm * 1000);
  }
}

export function clearMarkerAndCircle(map, st) {
  if (st.marker) { map.removeLayer(st.marker); st.marker = null; }
  if (st.circle) { map.removeLayer(st.circle); st.circle = null; }
}

export function updateHash(st) {
  const h = serializeHash({ lat: st.lat, lon: st.lon, radius: st.radius, month: st.month });
  history.replaceState(null, '', h);
}

export async function fetchCircle(st, signal) {
  return getCircle(st.lat, st.lon, st.radius, st.month, signal);
}

export { parseHash };