import { describe, expect, it } from 'vitest';
import { nearScale, orbRadius, placeOrbs } from './orbs';
import type { LonLat } from './geo';

const O: LonLat = [-73.99107, 40.72977];
// a dense cluster downtown plus a long tail, like a real night
const venues = Array.from({ length: 80 }, (_, i) => ({
  id: `v_${i}`,
  lon: O[0] + Math.cos(i * 2.4) * 0.0012 * (i + 1) * (i > 60 ? 2 : 1),
  lat: O[1] + Math.sin(i * 2.4) * 0.0009 * (i + 1) * (i > 60 ? 2 : 1),
}));

describe('orb view placement', () => {
  it('keeps a nearer venue nearer, and pulls far ones in', () => {
    const s = placeOrbs(O, venues, '2026-12-12');
    for (let i = 1; i < s.length; i++) expect(s[i].radius).toBeGreaterThanOrEqual(s[i - 1].radius);
    for (const x of s) expect(Math.hypot(...x.pos)).toBeCloseTo(x.radius, 6);
    expect(orbRadius(20000, 1000)).toBeLessThan(35);
    expect(orbRadius(20000, 1000)).toBeGreaterThan(orbRadius(10000, 1000));
  });
  it('is linear up to the scale and has no jump there', () => {
    expect(orbRadius(500, 1000) - orbRadius(250, 1000)).toBeCloseTo(orbRadius(750, 1000) - orbRadius(500, 1000), 9);
    expect(orbRadius(1000.001, 1000)).toBeCloseTo(orbRadius(1000, 1000), 4);
  });
  it('gives the same spots every time, and other ones on another night', () => {
    const a = placeOrbs(O, venues, '2026-12-12');
    expect(placeOrbs(O, [...venues].reverse(), '2026-12-12')).toEqual(a);
    expect(placeOrbs(O, venues, '2026-12-13')[0].pos).not.toEqual(a[0].pos);
  });
  it('keeps orbs from touching', () => {
    const s = placeOrbs(O, venues, '2026-12-12');
    for (let i = 0; i < s.length; i++) for (let j = 0; j < i; j++) {
      expect(Math.hypot(s[i].pos[0] - s[j].pos[0], s[i].pos[1] - s[j].pos[1], s[i].pos[2] - s[j].pos[2])).toBeGreaterThan(1.6);
    }
  });
  it('copes with none, one, and a venue at the origin', () => {
    expect(placeOrbs(O, [], 'n')).toEqual([]);
    expect(nearScale([])).toBeGreaterThan(0);
    expect(placeOrbs(O, [{ id: 'a', lon: O[0], lat: O[1] }], 'n')[0].radius).toBe(3);
  });
});
