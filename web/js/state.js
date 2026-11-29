export const DEFAULTS = { lat: 30.0, lon: 76.0, radius: 5, month: '2026-11' };
export const MONTH_MIN = '2005-01';
export const MONTH_MAX = '2027-12';
export const RADIUS_MIN = 1;
export const RADIUS_MAX = 20;

function clampRadius(v) {
  if (v === null || v === undefined || v === '') return null;
  const n = Math.round(Number(v));
  if (!Number.isFinite(n)) return null;
  return Math.max(RADIUS_MIN, Math.min(RADIUS_MAX, n));
}

function clampMonth(v) {
  if (typeof v !== 'string') return null;
  if (!/^\d{4}-\d{2}$/.test(v)) return null;
  if (v < MONTH_MIN || v > MONTH_MAX) return null;
  return v;
}

function clampCoord(v) {
  if (v === null || v === undefined) return null;
  const n = Number(v);
  if (!Number.isFinite(n)) return null;
  return n;
}

export function parseHash(h) {
  const out = {};
  if (typeof h !== 'string') return out;
  const p = new URLSearchParams(h.replace(/^#/, ''));
  const lat = clampCoord(p.get('lat'));
  const lon = clampCoord(p.get('lon'));
  const radius = clampRadius(p.get('radius'));
  const month = clampMonth(p.get('month'));
  if (lat !== null && lat >= -90 && lat <= 90) out.lat = lat;
  if (lon !== null && lon >= -180 && lon <= 180) out.lon = lon;
  if (radius !== null) out.radius = radius;
  if (month !== null) out.month = month;
  return out;
}

export function serializeHash(s) {
  const p = new URLSearchParams();
  p.set('lat', s.lat);
  p.set('lon', s.lon);
  p.set('radius', s.radius);
  p.set('month', s.month);
  return '#' + p.toString();
}