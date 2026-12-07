import { describe, expect, it } from 'vitest';
import { type LonLat, WalkGraph, haversine } from './graph';
import { route } from './astar';
import { crossStubs } from './stubs';

// 3 x 3 grid, ~100 m spacing, every edge named.
const DLON = 0.00118, DLAT = 0.0009;
const nodes: LonLat[] = [];
for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) nodes.push([-73.99 + c * DLON, 40.73 + r * DLAT]);
const names: ([string, string] | null)[] = [null, ['1st Street', '1 St'], ['2nd Street', '2 St'], ['3rd Street', '3 St'],
  ['A Avenue', 'A Av'], ['B Avenue', 'B Av'], ['C Avenue', 'C Av']];
const edges: { u: number; v: number; name: number }[] = [];
for (let r = 0; r < 3; r++) for (let c = 0; c < 2; c++) edges.push({ u: r * 3 + c, v: r * 3 + c + 1, name: 1 + r });
for (let r = 0; r < 2; r++) for (let c = 0; c < 3; c++) edges.push({ u: r * 3 + c, v: (r + 1) * 3 + c, name: 4 + c });
const g = WalkGraph.fromArrays(nodes, edges, names);

describe('crossStubs', () => {
  it('gives the first ~28 m of each street meeting the route, not the route itself', () => {
    const r = route(g, nodes[3], nodes[5])!; // along 2 St through node 4
    const stubs = crossStubs(g, r.coords);
    // node 3: A Av up/down; node 4: B Av up/down; node 5: C Av up/down
    expect(stubs.length).toBe(6);
    for (const s of stubs) {
      let L = 0;
      for (let i = 1; i < s.length; i++) L += haversine(s[i - 1][0], s[i - 1][1], s[i][0], s[i][1]);
      expect(L).toBeGreaterThan(26);
      expect(L).toBeLessThan(30);
      expect(Math.abs(s[0][1] - nodes[4][1])).toBeLessThan(1e-9); // starts on the route row
    }
  });
});
