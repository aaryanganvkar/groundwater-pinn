// Pure heatmap math: colour table, bilinear interpolation, projection helpers.
// Runs in the browser (global proj4) and in node (tests pass proj4 in).

export const DEPTH_MIN = 0;
export const DEPTH_MAX = 55;
export const GRID_ORIGIN_X = 484000.0;
export const GRID_ORIGIN_Y = 3184000.0;
export const CELL_M = 1000.0;
export const HALF = CELL_M / 2.0;

// Ramp stops: deep (light) -> shallow (dark)
const STOPS = [
  [0.0, [0xE3, 0xEE, 0xF8]],
  [0.33, [0x93, 0xBC, 0xE0]],
  [0.66, [0x3A, 0x78, 0xB8]],
  [1.0, [0x08, 0x30, 0x6B]],
];

function lerp(a, b, t) { return a + (b - a) * t; }

export function buildColourTable(n = 256) {
  const table = new Array(n);
  for (let i = 0; i < n; i++) {
    const t = i / (n - 1);
    let k = 0;
    while (k < STOPS.length - 2 && t > STOPS[k + 1][0]) k++;
    const t0 = STOPS[k][0], t1 = STOPS[k + 1][0];
    const f = (t - t0) / (t1 - t0);
    const c0 = STOPS[k][1], c1 = STOPS[k + 1][1];
    table[i] = [
      Math.round(lerp(c0[0], c1[0], f)),
      Math.round(lerp(c0[1], c1[1], f)),
      Math.round(lerp(c0[2], c1[2], f)),
    ];
  }
  return table;
}

const COLOUR = buildColourTable(256);

export function depthToColour(depth) {
  // 0 m (shallow) -> darkest (#08306B); 55 m (deep) -> lightest (#E3EEF8)
  let t = (depth - DEPTH_MIN) / (DEPTH_MAX - DEPTH_MIN);
  if (t < 0) t = 0;
  if (t > 1) t = 1;
  // invert: t=0 -> last table entry (dark), t=1 -> first (light)
  const idx = Math.round((1 - t) * 255);
  return COLOUR[idx];
}

// Build a lookup from "row,col" -> depth for a cell set.
export function buildCellMap(cells) {
  const m = new Map();
  const n = cells.depth.length;
  for (let i = 0; i < n; i++) {
    m.set(cells.row[i] + ',' + cells.col[i], cells.depth[i]);
  }
  return m;
}

// Fractional grid position from UTM easting/northing.
// Cell centres sit at origin + HALF + col*CELL.
export function utmToFractional(easting, northing) {
  return {
    col: (easting - GRID_ORIGIN_X - HALF) / CELL_M,
    row: (northing - GRID_ORIGIN_Y - HALF) / CELL_M,
  };
}

// Bilinear interpolation. cells = {row,col,depth} parallel arrays + cellMap.
// Returns {depth, validWeight} or null if <50% weight valid.
export function bilinearAt(easting, northing, cells, cellMap) {
  const f = utmToFractional(easting, northing);
  const c0 = Math.floor(f.col), r0 = Math.floor(f.row);
  const dc = f.col - c0, dr = f.row - r0;
  const corners = [
    [r0, c0, (1 - dc) * (1 - dr)],
    [r0, c0 + 1, dc * (1 - dr)],
    [r0 + 1, c0, (1 - dc) * dr],
    [r0 + 1, c0 + 1, dc * dr],
  ];
  let wsum = 0, vsum = 0, total = 0;
  for (const [r, c, w] of corners) {
    total += w;
    const v = cellMap.get(r + ',' + c);
    if (v !== undefined && !Number.isNaN(v)) {
      wsum += w;
      vsum += w * v;
    }
  }
  if (total <= 0) return null;
  const validWeight = wsum / total;
  if (validWeight < 0.5) return null;
  return { depth: vsum / wsum, validWeight };
}

// Nearest-cell lookup (raw mode).
export function nearestAt(easting, northing, cells, cellMap) {
  const f = utmToFractional(easting, northing);
  const r = Math.round(f.row), c = Math.round(f.col);
  const v = cellMap.get(r + ',' + c);
  if (v === undefined || Number.isNaN(v)) return null;
  return { depth: v, validWeight: 1 };
}

export function makeProj4(proj4) {
  // EPSG:32643 <-> EPSG:4326 and Web Mercator helpers.
  const utm = '+proj=utm +zone=43 +datum=WGS84 +units=m +no_defs';
  const wgs = '+proj=longlat +datum=WGS84 +no_defs';
  const merc = '+proj=merc +a=6378137 +b=6378137 +lat_ts=0 +lon_0=0 +x_0=0 +y_0=0 +k=1 +units=m +nadgrids=@null +no_defs';
  return {
    lonlatToUtm(lon, lat) { return proj4(wgs, utm, [lon, lat]); },
    utmToLonlat(x, y) { return proj4(utm, wgs, [x, y]); },
    lonlatToMerc(lon, lat) { return proj4(wgs, merc, [lon, lat]); },
    mercToLonlat(x, y) { return proj4(merc, wgs, [x, y]); },
  };
}