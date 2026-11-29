import { buildCellMap, bilinearAt, nearestAt, depthToColour, makeProj4 } from './heatmap-core.js';

const SIZE = 128;
const OPACITY = 0.75;

export function createHeatmap(map, proj4lib) {
  const proj = makeProj4(proj4lib);
  let overlay = null;
  let canvas = null;
  let rawMode = false;
  // cache: key = centre+radius -> { utm: Float64Array(SIZE*SIZE*2), inside: Uint8Array }
  let cacheKey = null;
  let cache = null;

  function buildCache(lat, lon, radiusKm) {
    const r_m = radiusKm * 1000.0;
    const [cx, cy] = proj.lonlatToMerc(lon, lat);
    const half = r_m * 1.05;
    const x0 = cx - half, x1 = cx + half;
    const y0 = cy - half, y1 = cy + half;
    const utm = new Float64Array(SIZE * SIZE * 2);
    const inside = new Uint8Array(SIZE * SIZE);
    for (let py = 0; py < SIZE; py++) {
      const my = y1 - (py + 0.5) / SIZE * (y1 - y0);
      for (let px = 0; px < SIZE; px++) {
        const mx = x0 + (px + 0.5) / SIZE * (x1 - x0);
        const dx = mx - cx, dy = my - cy;
        const idx = py * SIZE + px;
        if (dx * dx + dy * dy > r_m * r_m) { inside[idx] = 0; continue; }
        inside[idx] = 1;
        const [lon2, lat2] = proj.mercToLonlat(mx, my);
        const [ex, ny] = proj.lonlatToUtm(lon2, lat2);
        utm[idx * 2] = ex; utm[idx * 2 + 1] = ny;
      }
    }
    return { x0, x1, y0, y1, cx, cy, r_m, utm, inside };
  }

  function draw(data, lat, lon, radiusKm) {
    const key = lat.toFixed(6) + ',' + lon.toFixed(6) + ',' + radiusKm;
    if (key !== cacheKey) {
      cacheKey = key;
      cache = buildCache(lat, lon, radiusKm);
    }
    const { x0, x1, y0, y1, utm, inside } = cache;

    if (!canvas) {
      canvas = document.createElement('canvas');
      canvas.width = SIZE; canvas.height = SIZE;
    }
    const ctx = canvas.getContext('2d');
    const img = ctx.createImageData(SIZE, SIZE);
    const buf = img.data;
    const cellMap = buildCellMap(data.cells);

    for (let idx = 0; idx < SIZE * SIZE; idx++) {
      if (!inside[idx]) continue; // outside circle -> transparent
      const ex = utm[idx * 2], ny = utm[idx * 2 + 1];
      const res = rawMode ? nearestAt(ex, ny, data.cells, cellMap) : bilinearAt(ex, ny, data.cells, cellMap);
      if (!res) continue;
      const [r, g, b] = depthToColour(res.depth);
      const o = idx * 4;
      buf[o] = r; buf[o + 1] = g; buf[o + 2] = b; buf[o + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);

    const nw = proj.mercToLonlat(x0, y1);
    const se = proj.mercToLonlat(x1, y0);
    const bounds = [[se[1], se[0]], [nw[1], nw[0]]];

    if (!overlay) {
      overlay = L.imageOverlay(canvas.toDataURL(), bounds, { opacity: OPACITY, interactive: false });
      overlay.addTo(map);
    } else {
      overlay.setBounds(bounds);
      overlay.setUrl(canvas.toDataURL());
    }
    return { canvas, overlay, bounds };
  }

  return {
    draw,
    setRaw(v) { rawMode = !!v; },
    get canvas() { return canvas; },
    get overlay() { return overlay; },
  };
}