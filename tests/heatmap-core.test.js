import { describe, test, expect } from 'vitest';
import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, resolve } from 'path';
import proj4 from 'proj4';
import {
  depthToColour, buildColourTable, bilinearAt, nearestAt,
  utmToFractional, buildCellMap, makeProj4,
  DEPTH_MIN, DEPTH_MAX, GRID_ORIGIN_X, GRID_ORIGIN_Y, HALF, CELL_M,
} from '../web/js/heatmap-core.js';

const __dirname = dirname(fileURLToPath(import.meta.url));

function flatCells(depth, n = 5) {
  const cells = { row: [], col: [], depth: [] };
  for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) {
    cells.row.push(r); cells.col.push(c); cells.depth.push(depth);
  }
  return cells;
}

describe('colour scale', () => {
  test('0 m is darkest, 55 m is lightest', () => {
    const d0 = depthToColour(0), d55 = depthToColour(55);
    // darkest = lowest sum
    const sum = c => c[0] + c[1] + c[2];
    expect(sum(d0)).toBeLessThan(sum(d55));
  });
  test('values above 55 clamp to lightest', () => {
    expect(depthToColour(100)).toEqual(depthToColour(55));
  });
  test('values below 0 clamp to darkest', () => {
    expect(depthToColour(-10)).toEqual(depthToColour(0));
  });
  test('table has 256 entries', () => {
    expect(buildColourTable(256).length).toBe(256);
  });
});

describe('bilinear interpolation', () => {
  test('flat field gives one colour / value', () => {
    const cells = flatCells(20);
    const cm = buildCellMap(cells);
    // centre of cell (2,2)
    const ex = GRID_ORIGIN_X + HALF + 2 * CELL_M;
    const ny = GRID_ORIGIN_Y + HALF + 2 * CELL_M;
    const r = bilinearAt(ex, ny, cells, cm);
    expect(r.depth).toBeCloseTo(20, 6);
  });

  test('at a cell centre the value equals that cell within 0.01', () => {
    const cells = { row: [0, 0, 1, 1], col: [0, 1, 0, 1], depth: [10, 20, 30, 40] };
    const cm = buildCellMap(cells);
    // cell (1,1) centre
    const ex = GRID_ORIGIN_X + HALF + 1 * CELL_M;
    const ny = GRID_ORIGIN_Y + HALF + 1 * CELL_M;
    const r = bilinearAt(ex, ny, cells, cm);
    expect(r.depth).toBeCloseTo(40, 6);
  });

  test('linear gradient gives monotonic values', () => {
    const cells = { row: [], col: [], depth: [] };
    for (let r = 0; r < 6; r++) for (let c = 0; c < 6; c++) {
      cells.row.push(r); cells.col.push(c); cells.depth.push(c * 5);
    }
    const cm = buildCellMap(cells);
    let prev = -Infinity;
    for (let c = 0; c < 5; c++) {
      const ex = GRID_ORIGIN_X + HALF + (c + 0.5) * CELL_M;
      const ny = GRID_ORIGIN_Y + HALF + 2 * CELL_M;
      const r = bilinearAt(ex, ny, cells, cm);
      expect(r.depth).toBeGreaterThan(prev);
      prev = r.depth;
    }
  });

  test('missing-neighbour renormalisation works', () => {
    // 3 of 4 corners valid, weights renormalise
    const cells = { row: [0, 0, 1], col: [0, 1, 0], depth: [10, 20, 30] };
    const cm = buildCellMap(cells);
    // point near cell (0,0) centre, slightly toward (0,1)
    const ex = GRID_ORIGIN_X + HALF + 0.25 * CELL_M;
    const ny = GRID_ORIGIN_Y + HALF + 0.25 * CELL_M;
    const r = bilinearAt(ex, ny, cells, cm);
    expect(r).not.toBeNull();
    expect(r.validWeight).toBeGreaterThan(0.5);
    expect(r.depth).toBeGreaterThan(0);
  });

  test('pixel transparent below 50 percent valid weight', () => {
    // only 1 of 4 corners valid, and point near the empty corner
    const cells = { row: [0], col: [0], depth: [10] };
    const cm = buildCellMap(cells);
    // point near cell (1,1) -> only (0,0) contributes tiny weight
    const ex = GRID_ORIGIN_X + HALF + 1.4 * CELL_M;
    const ny = GRID_ORIGIN_Y + HALF + 1.4 * CELL_M;
    const r = bilinearAt(ex, ny, cells, cm);
    expect(r).toBeNull();
  });
});

describe('nearest cell (raw mode)', () => {
  test('nearest returns the exact cell value at a centre', () => {
    const cells = flatCells(20);
    const cm = buildCellMap(cells);
    const ex = GRID_ORIGIN_X + HALF + 2 * CELL_M;
    const ny = GRID_ORIGIN_Y + HALF + 2 * CELL_M;
    const r = nearestAt(ex, ny, cells, cm);
    expect(r.depth).toBe(20);
  });
});

describe('projection parity with pyproj', () => {
  const vecs = JSON.parse(readFileSync(resolve(__dirname, 'fixtures/proj_vectors.json'), 'utf8'));
  const proj = makeProj4(proj4);
  test('20 vectors match within 1 m', () => {
    let maxErr = 0;
    for (const v of vecs) {
      const [x, y] = proj.lonlatToUtm(v.lon, v.lat);
      const err = Math.hypot(x - v.easting, y - v.northing);
      maxErr = Math.max(maxErr, err);
    }
    console.log('max projection error m:', maxErr);
    expect(maxErr).toBeLessThan(1.0);
  });
  test('round trip within 1 m', () => {
    for (const v of vecs) {
      const [x, y] = proj.lonlatToUtm(v.lon, v.lat);
      const [lon2, lat2] = proj.utmToLonlat(x, y);
      const [x2, y2] = proj.lonlatToUtm(lon2, lat2);
      expect(Math.hypot(x - x2, y - y2)).toBeLessThan(1.0);
    }
  });
});