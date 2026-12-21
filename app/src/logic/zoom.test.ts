import { describe, expect, it } from 'vitest';
import { firstView, searchView, spanOf, ZOOM_RULE, type ZoomCandidate } from './zoom';
import { fallbackPoint } from './fallback';
import { inNYC, offset, type LonLat } from './geo';

const O: LonLat = [-73.99107, 40.72977]; // Astor Place

/** A candidate `m` metres walk away, placed `m / 1.25` m north-east-ish of the origin. */
function cand(id: string, m: number | null, dx?: number, dy?: number): ZoomCandidate {
  const d = (m ?? 3000) / 1.25;
  const [lon, lat] = offset(O, dx ?? d * 0.6, dy ?? d * 0.8);
  return { id, lon, lat, meters: m };
}

describe('firstView (zoom rule)', () => {
  it('fits the origin plus the nearest 3 shows', () => {
    const c = [cand('a', 900), cand('b', 300), cand('c', 1500), cand('d', 600), cand('e', 1200), cand('f', 1800), cand('g', 2000)];
    const v = firstView(O, c);
    expect(v.ids).toEqual(['b', 'd', 'a']);
    const [[w, s], [e, n]] = v.bounds;
    for (const id of v.ids) {
      const x = c.find((k) => k.id === id)!;
      expect(x.lon).toBeGreaterThanOrEqual(w);
      expect(x.lon).toBeLessThanOrEqual(e);
      expect(x.lat).toBeGreaterThanOrEqual(s);
      expect(x.lat).toBeLessThanOrEqual(n);
    }
    const far = c.find((k) => k.id === 'g')!;
    expect(far.lat > n || far.lon > e).toBe(true);
  });

  it('always shows exactly 3 when there are 3, even past a 30-minute walk', () => {
    const c = [cand('a', 400), cand('b', 2600), cand('c', 3000), cand('d', 3400)];
    expect(firstView(O, c).ids).toEqual(['a', 'b', 'c']);
  });

  it('caps the view at a 30-minute walk (2.4 km)', () => {
    const c = [cand('a', 400), cand('b', 800), cand('c', 1100), cand('d', 2600), cand('e', 3000)];
    expect(firstView(O, c).ids).toEqual(['a', 'b', 'c']);
  });

  it('widens just enough to include the nearest 3 when fewer fall inside the cap', () => {
    const c = [cand('a', 500), cand('b', 2900), cand('c', 3500), cand('d', 5000)];
    expect(firstView(O, c).ids).toEqual(['a', 'b', 'c']);
    // unknown walking distances sort last (by straight line) but still count towards the nearest 3
    const u = [cand('a', 700), cand('x', null, 2000, 0), cand('y', null, 9000, 0)];
    expect(firstView(O, u).ids).toEqual(['a', 'x', 'y']);
  });

  it('never zooms closer than a few blocks', () => {
    const v = firstView(O, [cand('a', 60, 20, 30), cand('b', 80, -30, 20), cand('c', 90, 10, -40)]);
    const [w, h] = spanOf(v.bounds);
    expect(w).toBeGreaterThanOrEqual(ZOOM_RULE.minSpanMeters - 1);
    expect(h).toBeGreaterThanOrEqual(ZOOM_RULE.minSpanMeters - 1);
  });

  it('handles no shows at all', () => {
    const v = firstView(O, []);
    expect(v.ids).toEqual([]);
    expect(spanOf(v.bounds)[0]).toBeGreaterThan(400);
  });
});

describe('searchView', () => {
  const span: [number, number] = [1600, 1600];
  it('keeps the first-load span when it holds 3 to 5 shows', () => {
    const c = [cand('a', 300), cand('b', 500), cand('c', 700), cand('far', 4000, 3000, 3000)];
    const v = searchView(O, c, span);
    expect(v.ids).toEqual(['a', 'b', 'c']);
    const [w, h] = spanOf(v.bounds);
    expect(Math.round(w)).toBe(1600);
    expect(Math.round(h)).toBe(1600);
  });
  it('zooms in to the nearest 3 when the span would hold more', () => {
    const c = ['a', 'b', 'c', 'd', 'e', 'f', 'g'].map((id, i) => cand(id, 100 + i * 80));
    const v = searchView(O, c, span);
    expect(v.ids).toEqual(['a', 'b', 'c']);
    expect(spanOf(v.bounds)[1]).toBeLessThan(1600);
  });
  it('widens to the nearest 3 when the span holds only 1 or 2', () => {
    const c = [cand('a', 300), cand('b', 500), cand('far', 4000, 3000, 3000), cand('farther', 5000, 3600, 3600)];
    const v = searchView(O, c, span);
    expect(v.ids).toEqual(['a', 'b', 'far']);
    const [w, h] = spanOf(v.bounds);
    expect(w).toBeGreaterThan(1600);
    expect(h).toBeGreaterThan(1600);
  });
  it('falls back to the first-load rule when the span holds none', () => {
    const v = searchView(O, [cand('x', 2000, 1500, 1500), cand('y', 2300, 1700, 1600), cand('z', 2900, 2000, 1900)], span);
    expect(v.ids).toEqual(['x', 'y', 'z']);
  });
});

describe('fallbackPoint', () => {
  const seq = (...xs: number[]) => { let i = 0; return () => xs[i++ % xs.length]; };
  it('lands near a cluster of 3+ venues', () => {
    const v = [
      { id: 'a', lon: -73.99, lat: 40.73 }, { id: 'b', lon: -73.992, lat: 40.731 }, { id: 'c', lon: -73.988, lat: 40.729 },
      { id: 'lonely', lon: -73.9, lat: 40.65 },
    ];
    for (const r of [0.01, 0.5, 0.99]) {
      const p = fallbackPoint(v, { random: seq(r, 0.3, 0.7) })!;
      expect(Math.abs(p[0] + 73.99)).toBeLessThan(0.004);
      expect(Math.abs(p[1] - 40.73)).toBeLessThan(0.003);
    }
  });
  it('uses the biggest cluster on a quiet night and null with no venues', () => {
    const v = [{ id: 'a', lon: -73.99, lat: 40.73 }, { id: 'b', lon: -73.95, lat: 40.68 }];
    expect(fallbackPoint(v, { random: seq(0.2) })).not.toBeNull();
    expect(fallbackPoint([])).toBeNull();
  });
});

describe('inNYC', () => {
  it('knows the five boroughs from their neighbours', () => {
    expect(inNYC([-73.99107, 40.72977])).toBe(true); // Astor Place
    expect(inNYC([-73.95, 40.68])).toBe(true); // Brooklyn
    expect(inNYC([-73.86, 40.75])).toBe(true); // Queens
    expect(inNYC([-73.89, 40.85])).toBe(true); // Bronx
    expect(inNYC([-74.15, 40.58])).toBe(true); // Staten Island
    expect(inNYC([-71.06, 42.36])).toBe(false); // Boston
    expect(inNYC([-74.032, 40.744])).toBe(false); // Hoboken
    expect(inNYC([-74.07, 40.72])).toBe(false); // Jersey City
    expect(inNYC([-73.65, 40.72])).toBe(false); // Nassau
  });
});
