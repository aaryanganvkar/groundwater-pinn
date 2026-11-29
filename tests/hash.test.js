import { describe, test, expect } from 'vitest';
import { parseHash, serializeHash } from '../web/js/state.js';

describe('hash round-trip', () => {
  test('serialises and parses radius and month', () => {
    const s = { lat: 30.1, lon: 76.2, radius: 5, month: '2026-11' };
    const p = parseHash(serializeHash(s));
    expect(p.radius).toBe(5);
    expect(p.month).toBe('2026-11');
    expect(p.lat).toBeCloseTo(30.1, 6);
    expect(p.lon).toBeCloseTo(76.2, 6);
  });
});

describe('hash garbage handling', () => {
  test('garbage radius is ignored', () => {
    expect(parseHash('#radius=abc').radius).toBeUndefined();
  });
  test('out-of-range radius clamps to 1..20', () => {
    expect(parseHash('#radius=99').radius).toBe(20);
    expect(parseHash('#radius=-5').radius).toBe(1);
    expect(parseHash('#radius=0').radius).toBe(1);
  });
  test('bad month is ignored', () => {
    expect(parseHash('#month=2030-01').month).toBeUndefined();
    expect(parseHash('#month=hello').month).toBeUndefined();
  });
  test('out-of-range lat/lon ignored', () => {
    expect(parseHash('#lat=999&lon=999').lat).toBeUndefined();
    expect(parseHash('#lat=10&lon=20').lat).toBe(10);
  });
  test('empty hash gives empty object', () => {
    expect(parseHash('')).toEqual({});
    expect(parseHash('#')).toEqual({});
  });
  test('non-numeric coords ignored', () => {
    expect(parseHash('#lat=foo&lon=bar').lat).toBeUndefined();
  });
});