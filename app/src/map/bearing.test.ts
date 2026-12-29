import { describe, expect, it } from 'vitest';
import { meters, type LonLat } from '../logic/geo';
import { BEARING, isAbove, screenOffset } from './bearing';

const ASTOR: LonLat = [-73.99107, 40.72977];
describe('map direction', () => {
  it('moves the given distance, and "up" follows the bearing', () => {
    const up = screenOffset(ASTOR, 0, 1000), right = screenOffset(ASTOR, 1000, 0);
    expect(meters(ASTOR, up)).toBeGreaterThan(985); expect(meters(ASTOR, up)).toBeLessThan(1015);
    const east = (up[0] - ASTOR[0]) * Math.cos((ASTOR[1] * Math.PI) / 180), north = up[1] - ASTOR[1];
    expect((Math.atan2(east, north) * 180) / Math.PI).toBeCloseTo(BEARING, 0);
    expect(isAbove(up, ASTOR)).toBe(true); expect(isAbove(ASTOR, up)).toBe(false);
    expect(right[0]).toBeGreaterThan(ASTOR[0]);
  });
});
