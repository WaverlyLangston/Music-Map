import { describe, expect, it } from 'vitest';
import { BADGE_MIN_PX, BADGE_PX, badgePx, spreadBadges, type Badge } from './badges';

const clear = (out: ([number, number] | null)[], d: number) => {
  const l = out.filter((p): p is [number, number] => !!p);
  for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) expect(Math.hypot(l[i][0] - l[j][0], l[i][1] - l[j][1])).toBeGreaterThanOrEqual(d);
};

describe('train line labels', () => {
  it('start smaller than before and halve in two zoom levels', () => {
    expect(badgePx(13, 13)).toBe(BADGE_PX);
    expect(badgePx(12, 13)).toBe(BADGE_PX);
    expect(badgePx(14, 13)).toBeCloseTo(BADGE_PX * 0.707, 1);
    expect(badgePx(15, 13)).toBeLessThanOrEqual(BADGE_PX * 0.54);
    expect(badgePx(18, 13)).toBe(BADGE_MIN_PX);
  });
  it('are small close in, even when the route is first drawn there', () => {
    expect(badgePx(17, 17)).toBeLessThan(BADGE_PX * 0.55);
  });
  it('stay put when there is room', () => {
    expect(spreadBadges([{ ref: 'R', at: [10, 10] }, { ref: 'M', at: [60, 10] }], 17)).toEqual([[10, 10], [60, 10]]);
  });
  it('stand side by side at one station', () => {
    const out = spreadBadges([{ ref: 'R', at: [50, 50] }, { ref: 'M', at: [50, 50] }], 17);
    clear(out, 17);
    expect(out[0]![1]).toBeCloseTo(50); expect(out[1]![0] - out[0]![0]).toBeLessThan(20);
  });
  it('draw one label when the same line would touch itself', () => {
    expect(spreadBadges([{ ref: 'R', at: [50, 50] }, { ref: 'R', at: [55, 50] }], 17)[1]).toBeNull();
  });
  it('never overlap, crowded and among dots', () => {
    let s = 3;
    const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    for (let k = 0; k < 300; k++) {
      const b: Badge[] = [...'RMQ6LACE'].map((ref) => ({ ref, at: [rnd() * 50, rnd() * 50] }));
      clear(spreadBadges(b, 17, [{ at: [25, 25], r: 8 }, { at: [40, 10], r: 8 }]), 17);
    }
  });
});
