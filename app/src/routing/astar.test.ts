import { existsSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { type LonLat, type WalkMeta, WalkGraph } from './graph';
import { route, routeMany, WALK_M_PER_MIN } from './astar';

// 3 x 3 grid, ~100 m spacing. Rows are named streets, columns named avenues.
//   6 - 7 - 8     row 2: '3rd St'
//   |   |   |
//   3 - 4 - 5     row 1: '2nd St'
//   |   |   |
//   0 - 1 - 2     row 0: '1st St'      columns: 'A Av', 'B Av', 'C Av'
const DLON = 0.00118; // ~100 m at 40.73
const DLAT = 0.0009; // ~100 m
const nodes: LonLat[] = [];
for (let r = 0; r < 3; r++) for (let c = 0; c < 3; c++) nodes.push([-73.99 + c * DLON, 40.73 + r * DLAT]);
const names: ([string, string] | null)[] = [null, ['1st Street', '1 St'], ['2nd Street', '2 St'], ['3rd Street', '3 St'],
  ['A Avenue', 'A Av'], ['B Avenue', 'B Av'], ['C Avenue', 'C Av']];
const edges: { u: number; v: number; name: number }[] = [];
for (let r = 0; r < 3; r++) for (let c = 0; c < 2; c++) edges.push({ u: r * 3 + c, v: r * 3 + c + 1, name: 1 + r });
for (let r = 0; r < 2; r++) for (let c = 0; c < 3; c++) edges.push({ u: r * 3 + c, v: (r + 1) * 3 + c, name: 4 + c });
const grid = WalkGraph.fromArrays(nodes, edges, names);

describe('route (A*)', () => {
  it('walks the grid corner to corner with per-street segments', () => {
    const r = route(grid, nodes[0], nodes[8])!;
    expect(r).not.toBeNull();
    expect(r.meters).toBeGreaterThan(390);
    expect(r.meters).toBeLessThan(410);
    expect(r.minutes).toBeCloseTo(r.meters / WALK_M_PER_MIN, 0);
    expect(r.coords[0][0]).toBeCloseTo(nodes[0][0], 6);
    expect(r.coords[r.coords.length - 1][1]).toBeCloseTo(nodes[8][1], 6);
    // consecutive pieces of the same street are merged
    for (let i = 1; i < r.streets.length; i++) expect(r.streets[i].name).not.toBe(r.streets[i - 1].name);
    const total = r.streets.reduce((a, s) => a + s.meters, 0);
    expect(Math.abs(total - r.meters)).toBeLessThan(3);
    expect(r.streets[0].sign).toMatch(/St|Av/);
  });

  it('snaps mid-edge starts and ends and adds the off-street legs', () => {
    // start 20 m south of the middle of 1st St between 0 and 1; end on the middle of 3rd St between 7 and 8
    const from: LonLat = [-73.99 + DLON / 2, 40.73 - 0.00018];
    const to: LonLat = [-73.99 + 1.5 * DLON, 40.73 + 2 * DLAT];
    const r = route(grid, from, to)!;
    // 50 (to node 1) + 200 (up B Av) + 50 (along 3rd St) + ~20 off-street
    expect(r.meters).toBeGreaterThan(310);
    expect(r.meters).toBeLessThan(330);
    expect(r.streets.map((s) => s.sign)).toEqual(['1 St', 'B Av', '3 St']);
    expect(r.coords[0]).toEqual(from);
  });

  it('same-edge trips stay on the edge', () => {
    const r = route(grid, [-73.99 + DLON * 0.2, 40.73], [-73.99 + DLON * 0.8, 40.73])!;
    expect(r.meters).toBeGreaterThan(55);
    expect(r.meters).toBeLessThan(65);
    expect(r.streets).toHaveLength(1);
  });

  it('routeMany agrees with route and respects maxMeters', () => {
    const targets: LonLat[] = [nodes[8], nodes[4], nodes[2]];
    const many = routeMany(grid, nodes[0], targets);
    targets.forEach((t, i) => expect(many[i]!.meters).toBe(route(grid, nodes[0], t)!.meters));
    const near = routeMany(grid, nodes[0], targets, { maxMeters: 250, geometry: false });
    expect(near[0]).toBeNull();
    expect(near[1]!.meters).toBeGreaterThan(190);
    expect(near[1]!.coords).toEqual([]);
  });

  it('folds short unnamed pieces into the neighbouring street', () => {
    const pts: LonLat[] = [[-73.99, 40.73], [-73.9888, 40.73], [-73.98868, 40.73], [-73.98748, 40.73], [-73.98628, 40.73]];
    const g = WalkGraph.fromArrays(pts, [{ u: 0, v: 1, name: 1 }, { u: 1, v: 2 }, { u: 2, v: 3, name: 1 },
      { u: 3, v: 4 }], names);
    const r = route(g, pts[0], pts[4])!;
    // 1st St, a 10 m unnamed join, 1st St again, then 100 m unnamed path (kept: longer than the fold limit)
    expect(r.streets.map((s) => s.name)).toEqual(['1st Street', null]);
    expect(r.streets[0].meters).toBeGreaterThan(205);
  });

  it('stays inside the origin component', () => {
    const g = WalkGraph.fromArrays([...nodes, [-73.985, 40.733], [-73.9845, 40.733]],
      [...edges, { u: 9, v: 10 }], names);
    const r = route(g, nodes[0], [-73.9848, 40.73302]);
    expect(r).not.toBeNull(); // snaps the far end onto the grid rather than the island
  });
});

// Real graph (only when app/public/data/graph/ has been fetched: bash scripts/fetch_app_assets.sh)
const here = dirname(fileURLToPath(import.meta.url));
const dataDir = resolve(here, '../../public/data/graph');
const haveReal = existsSync(resolve(dataDir, 'walk.bin'));

describe.skipIf(!haveReal)('real NYC walk graph', () => {
  it('Astor Place -> Webster Hall (125 E 11th St) is about 6-9 minutes', () => {
    const meta = JSON.parse(readFileSync(resolve(dataDir, 'walk.json'), 'utf8')) as WalkMeta;
    const b = readFileSync(resolve(dataDir, 'walk.bin'));
    const g = WalkGraph.decode(meta, b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
    const t0 = performance.now();
    const r = route(g, [-73.99107, 40.72977], [-73.98917, 40.73195])!;
    const ms = performance.now() - t0;
    expect(r).not.toBeNull();
    expect(r.minutes).toBeGreaterThan(4);
    expect(r.minutes).toBeLessThan(9);
    expect(ms).toBeLessThan(500);
    expect(r.streets.some((s) => s.name && /11th|Third|3rd|Fourth|4th|Lafayette|Astor|Cooper|Stuyvesant|Broadway/.test(s.name))).toBe(true);
  });
});
