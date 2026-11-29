export function downloadCsv(data, month) {
  const c = data.cells;
  const header = 'easting,northing,lon,lat,depth,range90,spread,zone,inside,month';
  const rows = [header];
  // compute lon/lat via proj4 (global)
  for (let i = 0; i < c.depth.length; i++) {
    if (!c.inside[i]) continue;
    const [lon, lat] = proj4('+proj=utm +zone=43 +datum=WGS84 +units=m +no_defs',
      '+proj=longlat +datum=WGS84 +no_defs', [c.easting[i], c.northing[i]]);
    rows.push([
      c.easting[i].toFixed(1), c.northing[i].toFixed(1),
      lon.toFixed(6), lat.toFixed(6),
      c.depth[i].toFixed(3), c.range90[i].toFixed(3), c.spread[i].toFixed(3),
      c.zone[i], c.inside[i] ? 1 : 0, month,
    ].join(','));
  }
  const blob = new Blob([rows.join('\n')], { type: 'text/csv' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = 'circle_' + month + '.csv';
  a.click();
  URL.revokeObjectURL(url);
  return rows.length - 1; // data row count
}

export async function shareLink() {
  const url = location.href;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    await navigator.clipboard.writeText(url);
  } else {
    const ta = document.createElement('textarea');
    ta.value = url; document.body.appendChild(ta); ta.select();
    document.execCommand('copy'); document.body.removeChild(ta);
  }
  return url;
}