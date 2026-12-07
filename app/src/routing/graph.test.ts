import { describe, expect, it } from 'vitest';
import { haversine, type LonLat, type WalkMeta, WalkGraph } from './graph';

/** Encode a graph in the walk.bin layout written by scripts/build_walk_graph.py. */
export function encode(nodes: LonLat[], edges: { u: number; v: number; len: number; name: number; geom?: LonLat[] }[],
  names: ([string, string] | null)[], origin: LonLat = [-74.27, 40.48], quant = 1e-5): { meta: WalkMeta; buf: ArrayBuffer } {
  const q = (p: LonLat) => [Math.round((p[0] - origin[0]) / quant), Math.round((p[1] - origin[1]) / quant)];
  const geom = edges.flatMap((e) => (e.geom ?? []).flatMap(q));
  const blocks: [string, ArrayLike<number>, 'uint16' | 'uint32' | 'float32'][] = [
    ['nodes', nodes.flatMap(q), 'uint16'],
    ['u', edges.map((e) => e.u), 'uint32'],
    ['v', edges.map((e) => e.v), 'uint32'],
    ['len', edges.map((e) => e.len), 'float32'],
    ['name', edges.map((e) => e.name), 'uint16'],
    ['ngeom', edges.map((e) => e.geom?.length ?? 0), 'uint16'],
    ['geom', geom, 'uint16'],
  ];
  const layout: WalkMeta['layout'] = {};
  let off = 0;
  for (const [k, a, t] of blocks) {
    const bytes = a.length * (t === 'uint16' ? 2 : 4);
    layout[k] = { offset: off, bytes, type: t };
    off += bytes + ((4 - (bytes % 4)) % 4);
  }
  const buf = new ArrayBuffer(off);
  for (const [k, a, t] of blocks) {
    const C = t === 'uint16' ? Uint16Array : t === 'uint32' ? Uint32Array : Float32Array;
    new C(buf, layout[k].offset, a.length).set(Array.from(a));
  }
  return {
    meta: { version: 1, nodes: nodes.length, edges: edges.length, geomPoints: geom.length / 2, quant, origin, layout, names },
    buf,
  };
}

describe('WalkGraph', () => {
  const nodes: LonLat[] = [[-73.99, 40.73], [-73.989, 40.73], [-73.989, 40.731]];
  const names: ([string, string] | null)[] = [null, ['East 4th Street', 'E 4 St'], ['Lafayette Street', 'Lafayette St']];

  it('decodes the binary layout', () => {
    const { meta, buf } = encode(nodes, [
      { u: 0, v: 1, len: 84.4, name: 1, geom: [[-73.9895, 40.7301]] },
      { u: 1, v: 2, len: 111.2, name: 2 },
    ], names);
    const g = WalkGraph.decode(meta, buf);
    expect(g.n).toBe(3);
    expect(g.m).toBe(2);
    expect(g.lon[1]).toBeCloseTo(-73.989, 5);
    expect(g.lat[2]).toBeCloseTo(40.731, 5);
    expect(g.elen[0]).toBeCloseTo(84.4, 3);
    expect(g.name(0)).toEqual({ name: 'East 4th Street', sign: 'E 4 St' });
    expect(g.edgePoints(0)).toHaveLength(3);
    expect(g.edgePoints(0)[1][1]).toBeCloseTo(40.7301, 5);
    expect(g.comp[0]).toBe(g.comp[2]);
  });

  it('snaps onto the nearest edge point and finds the nearest node', () => {
    const g = WalkGraph.fromArrays(nodes, [{ u: 0, v: 1, name: 1 }, { u: 1, v: 2, name: 2 }], names);
    const s = g.snap(-73.9895, 40.7302)!;
    expect(s.edge).toBe(0);
    expect(s.point[1]).toBeCloseTo(40.73, 6);
    expect(s.t).toBeCloseTo(g.elen[0] / 2, 0);
    expect(s.dist).toBeCloseTo(haversine(-73.9895, 40.7302, -73.9895, 40.73), 0);
    expect(g.nearestNode(-73.98901, 40.7309)).toBe(2);
  });

  it('slices edges in both directions', () => {
    const g = WalkGraph.fromArrays(nodes, [{ u: 0, v: 1 }]);
    const L = g.elen[0];
    const fwd = g.slice(0, 0, L / 2);
    const back = g.slice(0, L / 2, 0);
    expect(fwd[0][0]).toBeCloseTo(-73.99, 6);
    expect(fwd[fwd.length - 1][0]).toBeCloseTo(-73.9895, 6);
    expect(back[0][0]).toBeCloseTo(-73.9895, 6);
  });
});
