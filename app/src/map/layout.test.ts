import { describe, expect, it } from 'vitest';
import { Occupancy, placeCards, type CardPlacement } from './layout';

const overlap = (a: CardPlacement, aw: number, ah: number, b: CardPlacement, bw: number, bh: number) =>
  a.x < b.x + bw && b.x < a.x + aw && a.y < b.y + bh && b.y < a.y + ah;

describe('card placement', () => {
  it('places cards next to their dots without overlapping each other or hard cells', () => {
    const occ = new Occupancy(390, 780);
    occ.markRect(0, 0, 390, 80, 2); // search bar
    occ.markLine([[40, 400], [350, 400]], 6, 2); // a walking route (hard)
    const specs = [
      { anchor: [150, 400] as [number, number], w: 150, h: 56, dotR: 9 },
      { anchor: [170, 410] as [number, number], w: 150, h: 56, dotR: 9 },
      { anchor: [200, 390] as [number, number], w: 150, h: 56, dotR: 9 },
    ];
    const res = placeCards(occ, specs);
    for (let i = 0; i < res.length; i++) {
      const p = res[i], s = specs[i];
      expect(p.y, 'clear of the search bar').toBeGreaterThanOrEqual(80);
      expect(p.y + s.h <= 394 || p.y >= 406, 'clear of the route').toBe(true);
      expect(Number.isFinite(p.cost)).toBe(true);
      for (let j = i + 1; j < res.length; j++) expect(overlap(p, s.w, s.h, res[j], specs[j].w, specs[j].h)).toBe(false);
      const lead = Math.hypot(p.leader[1][0] - s.anchor[0], p.leader[1][1] - s.anchor[1]);
      expect(lead).toBeLessThanOrEqual(240);
    }
  });

  it('prefers hugging the dot when there is room', () => {
    const occ = new Occupancy(390, 780);
    const [p] = placeCards(occ, [{ anchor: [195, 400], w: 140, h: 50, dotR: 9 }]);
    const lead = Math.hypot(p.leader[1][0] - 195, p.leader[1][1] - 400);
    expect(lead).toBeLessThan(30);
  });
});
