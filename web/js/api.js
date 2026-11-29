export async function getMeta(signal) {
  const r = await fetch('/api/meta', { signal });
  if (!r.ok) throw new Error('meta ' + r.status);
  return r.json();
}

export async function getCircle(lat, lon, radiusKm, month, signal) {
  const p = new URLSearchParams({ lat: lat, lon: lon, radius_km: radiusKm, month: month });
  const r = await fetch('/api/circle?' + p.toString(), { signal });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) {
    const msg = (data && data.detail) ? data.detail : ('request failed ' + r.status);
    throw new Error(msg);
  }
  return data;
}