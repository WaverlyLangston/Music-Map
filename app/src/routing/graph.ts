// Pedestrian graph for routing: decodes graph/walk.bin per graph/walk.json (layout in scripts/build_walk_graph.py
// and docs/app/data-contract.md), builds adjacency, connected components and a grid index for snapping.

export type LonLat = [number, number];

export interface WalkMeta {
  version: number;
  nodes: number;
  edges: number;
  geomPoints: number;
  quant: number;
  origin: LonLat;
  bbox?: [number, number, number, number];
  littleEndian?: boolean;
  layout: Record<string, { offset: number; bytes: number; type: string }>;
  names: ([string, string] | null)[];
  speed_m_per_min?: number;
}

export interface EdgeInput {
  u: number;
  v: number;
  /** metres; defaults to the polyline length */
  len?: number;
  /** index into names (0 = unnamed) */
  name?: number;
  /** intermediate points from u towards v */
  geom?: LonLat[];
}

export interface Snap {
  edge: number;
  /** metres from the edge's u end along the edge (in stored-length units) */
  t: number;
  point: LonLat;
  /** straight-line metres from the query point to `point` */
  dist: number;
}

const R = 6371008.8;
const RAD = Math.PI / 180;

export function haversine(aLon: number, aLat: number, bLon: number, bLat: number): number {
  const p1 = aLat * RAD;
  const p2 = bLat * RAD;
  const dp = p2 - p1;
  const dl = (bLon - aLon) * RAD;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}

const CELL = 0.0025; // degrees (~250 m north–south)

export class WalkGraph {
  readonly n: number;
  readonly m: number;
  readonly lon: Float64Array;
  readonly lat: Float64Array;
  readonly eu: Uint32Array;
  readonly ev: Uint32Array;
  readonly elen: Float32Array;
  readonly ename: Uint16Array;
  /** geometry of edge e (intermediate points) is glon/glat[gstart[e] .. gstart[e+1]) */
  readonly gstart: Uint32Array;
  readonly glon: Float64Array;
  readonly glat: Float64Array;
  readonly adjStart: Uint32Array;
  readonly adjEdge: Uint32Array;
  readonly comp: Int32Array;
  readonly names: ([string, string] | null)[];
  /** polyline length of each edge in metres (shape as stored, may differ slightly from elen) */
  readonly plen: Float32Array;
  private grid = new Map<number, number[]>();

  constructor(a: {
    lon: Float64Array; lat: Float64Array; eu: Uint32Array; ev: Uint32Array; elen: Float32Array; ename: Uint16Array;
    gstart: Uint32Array; glon: Float64Array; glat: Float64Array; names: ([string, string] | null)[];
  }) {
    this.lon = a.lon; this.lat = a.lat; this.eu = a.eu; this.ev = a.ev; this.elen = a.elen; this.ename = a.ename;
    this.gstart = a.gstart; this.glon = a.glon; this.glat = a.glat; this.names = a.names;
    this.n = a.lon.length;
    this.m = a.eu.length;
    // adjacency (CSR)
    const deg = new Uint32Array(this.n + 1);
    for (let e = 0; e < this.m; e++) { deg[this.eu[e]]++; deg[this.ev[e]]++; }
    this.adjStart = new Uint32Array(this.n + 1);
    for (let i = 0; i < this.n; i++) this.adjStart[i + 1] = this.adjStart[i] + deg[i];
    this.adjEdge = new Uint32Array(this.adjStart[this.n]);
    const fill = this.adjStart.slice(0, this.n);
    for (let e = 0; e < this.m; e++) {
      this.adjEdge[fill[this.eu[e]]++] = e;
      this.adjEdge[fill[this.ev[e]]++] = e;
    }
    // components
    this.comp = new Int32Array(this.n).fill(-1);
    let c = 0;
    const stack: number[] = [];
    for (let s = 0; s < this.n; s++) {
      if (this.comp[s] >= 0) continue;
      this.comp[s] = c;
      stack.push(s);
      while (stack.length) {
        const x = stack.pop()!;
        for (let k = this.adjStart[x]; k < this.adjStart[x + 1]; k++) {
          const e = this.adjEdge[k];
          const y = this.eu[e] === x ? this.ev[e] : this.eu[e];
          if (this.comp[y] < 0) { this.comp[y] = c; stack.push(y); }
        }
      }
      c++;
    }
    // polyline lengths + grid index of edges by segment bbox
    this.plen = new Float32Array(this.m);
    for (let e = 0; e < this.m; e++) {
      let L = 0;
      let px = this.lon[this.eu[e]], py = this.lat[this.eu[e]];
      const cells = new Set<number>();
      const add = (x0: number, y0: number, x1: number, y1: number) => {
        const cx0 = Math.floor(Math.min(x0, x1) / CELL), cx1 = Math.floor(Math.max(x0, x1) / CELL);
        const cy0 = Math.floor(Math.min(y0, y1) / CELL), cy1 = Math.floor(Math.max(y0, y1) / CELL);
        for (let cx = cx0; cx <= cx1; cx++) for (let cy = cy0; cy <= cy1; cy++) cells.add(key(cx, cy));
      };
      for (let k = this.gstart[e]; k < this.gstart[e + 1]; k++) {
        const x = this.glon[k], y = this.glat[k];
        L += haversine(px, py, x, y); add(px, py, x, y);
        px = x; py = y;
      }
      const x = this.lon[this.ev[e]], y = this.lat[this.ev[e]];
      L += haversine(px, py, x, y); add(px, py, x, y);
      this.plen[e] = L;
      for (const k of cells) {
        let l = this.grid.get(k);
        if (!l) { l = []; this.grid.set(k, l); }
        l.push(e);
      }
    }
  }

  static decode(meta: WalkMeta, buf: ArrayBuffer): WalkGraph {
    const L = meta.layout;
    const u16 = (k: string) => new Uint16Array(buf, L[k].offset, L[k].bytes / 2);
    const u32 = (k: string) => new Uint32Array(buf, L[k].offset, L[k].bytes / 4);
    const f32 = (k: string) => new Float32Array(buf, L[k].offset, L[k].bytes / 4);
    const q = meta.quant;
    const [ox, oy] = meta.origin;
    const nodes = u16('nodes');
    const n = meta.nodes;
    const lon = new Float64Array(n), lat = new Float64Array(n);
    for (let i = 0; i < n; i++) { lon[i] = ox + nodes[2 * i] * q; lat[i] = oy + nodes[2 * i + 1] * q; }
    const ngeom = u16('ngeom');
    const m = meta.edges;
    const gstart = new Uint32Array(m + 1);
    for (let e = 0; e < m; e++) gstart[e + 1] = gstart[e] + ngeom[e];
    const g = u16('geom');
    const G = g.length / 2;
    const glon = new Float64Array(G), glat = new Float64Array(G);
    for (let i = 0; i < G; i++) { glon[i] = ox + g[2 * i] * q; glat[i] = oy + g[2 * i + 1] * q; }
    return new WalkGraph({
      lon, lat, eu: u32('u').slice(), ev: u32('v').slice(), elen: f32('len').slice(), ename: u16('name').slice(),
      gstart, glon, glat, names: meta.names,
    });
  }

  /** Build from plain arrays (tests, tools). */
  static fromArrays(nodes: LonLat[], edges: EdgeInput[], names: ([string, string] | null)[] = [null]): WalkGraph {
    const n = nodes.length, m = edges.length;
    const lon = Float64Array.from(nodes, (p) => p[0]);
    const lat = Float64Array.from(nodes, (p) => p[1]);
    const gstart = new Uint32Array(m + 1);
    edges.forEach((e, i) => { gstart[i + 1] = gstart[i] + (e.geom?.length ?? 0); });
    const glon = new Float64Array(gstart[m]), glat = new Float64Array(gstart[m]);
    edges.forEach((e, i) => (e.geom ?? []).forEach((p, k) => { glon[gstart[i] + k] = p[0]; glat[gstart[i] + k] = p[1]; }));
    const elen = new Float32Array(m);
    edges.forEach((e, i) => {
      if (e.len != null) { elen[i] = e.len; return; }
      const pts = [nodes[e.u], ...(e.geom ?? []), nodes[e.v]];
      let L = 0;
      for (let k = 1; k < pts.length; k++) L += haversine(pts[k - 1][0], pts[k - 1][1], pts[k][0], pts[k][1]);
      elen[i] = L;
    });
    void n;
    return new WalkGraph({
      lon, lat, eu: Uint32Array.from(edges, (e) => e.u), ev: Uint32Array.from(edges, (e) => e.v), elen,
      ename: Uint16Array.from(edges, (e) => e.name ?? 0), gstart, glon, glat, names,
    });
  }

  other(e: number, node: number): number {
    return this.eu[e] === node ? this.ev[e] : this.eu[e];
  }

  /** Full polyline of edge e from u to v. */
  edgePoints(e: number): LonLat[] {
    const pts: LonLat[] = [[this.lon[this.eu[e]], this.lat[this.eu[e]]]];
    for (let k = this.gstart[e]; k < this.gstart[e + 1]; k++) pts.push([this.glon[k], this.glat[k]]);
    pts.push([this.lon[this.ev[e]], this.lat[this.ev[e]]]);
    return pts;
  }

  /** Points of edge e between offsets a and b (metres from u, stored-length units); reversed when a > b. */
  slice(e: number, a: number, b: number): LonLat[] {
    const rev = a > b;
    let lo = Math.max(0, Math.min(a, b)), hi = Math.min(this.elen[e], Math.max(a, b));
    const scale = this.elen[e] > 0 ? this.plen[e] / this.elen[e] : 1;
    lo *= scale; hi *= scale;
    const pts = this.edgePoints(e);
    const out: LonLat[] = [];
    let acc = 0;
    for (let i = 1; i < pts.length; i++) {
      const p = pts[i - 1], q = pts[i];
      const d = haversine(p[0], p[1], q[0], q[1]);
      const s0 = acc, s1 = acc + d;
      if (s1 >= lo && s0 <= hi) {
        const f0 = d > 0 ? Math.max(0, (lo - s0) / d) : 0;
        const f1 = d > 0 ? Math.min(1, (hi - s0) / d) : 1;
        const A: LonLat = [p[0] + (q[0] - p[0]) * f0, p[1] + (q[1] - p[1]) * f0];
        const B: LonLat = [p[0] + (q[0] - p[0]) * f1, p[1] + (q[1] - p[1]) * f1];
        if (!out.length) out.push(A);
        out.push(B);
      }
      acc = s1;
      if (acc > hi) break;
    }
    if (!out.length) out.push(pts[0]);
    return rev ? out.reverse() : out;
  }

  /** Nearest graph node (grid search; falls back to a scan when the grid is empty around the point). */
  nearestNode(lon: number, lat: number): number {
    const s = this.snap(lon, lat);
    if (s) return s.t <= this.elen[s.edge] / 2 ? this.eu[s.edge] : this.ev[s.edge];
    let best = -1, bd = Infinity;
    for (let i = 0; i < this.n; i++) {
      const d = haversine(lon, lat, this.lon[i], this.lat[i]);
      if (d < bd) { bd = d; best = i; }
    }
    return best;
  }

  /** Nearest point on any edge to (lon, lat), searching up to `maxRings` grid rings out. */
  snap(lon: number, lat: number, maxRings = 6, comp?: number): Snap | null {
    const cx = Math.floor(lon / CELL), cy = Math.floor(lat / CELL);
    const k = Math.cos(lat * RAD);
    let best = null as Snap | null;
    const seen = new Set<number>();
    for (let r = 0; r <= maxRings; r++) {
      for (let x = cx - r; x <= cx + r; x++) {
        for (let y = cy - r; y <= cy + r; y++) {
          if (Math.max(Math.abs(x - cx), Math.abs(y - cy)) !== r) continue;
          const l = this.grid.get(key(x, y));
          if (!l) continue;
          for (const e of l) {
            if (seen.has(e)) continue;
            seen.add(e);
            if (comp != null && this.comp[this.eu[e]] !== comp) continue;
            const c = this.projectOnEdge(e, lon, lat, k);
            if (!best || c.dist < best.dist) best = c;
          }
        }
      }
      // ring r covers everything within r*CELL (in latitude metres, conservatively scaled by cos for longitude)
      if (best && best.dist < r * CELL * 111320 * k) break;
    }
    return best;
  }

  /** Nearest point on an edge that passes `ok`, within `maxM` metres. */
  nearestEdge(lon: number, lat: number, ok: (e: number) => boolean, maxM: number): Snap | null {
    const cx = Math.floor(lon / CELL), cy = Math.floor(lat / CELL);
    const k = Math.cos(lat * RAD);
    const r = Math.ceil(maxM / (CELL * 111320 * k));
    let best: Snap | null = null;
    for (let x = cx - r; x <= cx + r; x++) for (let y = cy - r; y <= cy + r; y++) {
      for (const e of this.grid.get(key(x, y)) ?? []) {
        if (!ok(e)) continue;
        const c = this.projectOnEdge(e, lon, lat, k);
        if (c.dist <= maxM && (!best || c.dist < best.dist)) best = c;
      }
    }
    return best;
  }

  private projectOnEdge(e: number, lon: number, lat: number, k: number): Snap {
    const pts = this.edgePoints(e);
    let bestD = Infinity, bestP: LonLat = pts[0], bestAlong = 0, acc = 0;
    for (let i = 1; i < pts.length; i++) {
      const p = pts[i - 1], q = pts[i];
      const ax = p[0] * k, ay = p[1], bx = q[0] * k, by = q[1], px = lon * k, py = lat;
      const dx = bx - ax, dy = by - ay;
      const L2 = dx * dx + dy * dy;
      const t = L2 === 0 ? 0 : Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / L2));
      const P: LonLat = [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
      const d = haversine(lon, lat, P[0], P[1]);
      const seg = haversine(p[0], p[1], q[0], q[1]);
      if (d < bestD) { bestD = d; bestP = P; bestAlong = acc + seg * t; }
      acc += seg;
    }
    const scale = this.plen[e] > 0 ? this.elen[e] / this.plen[e] : 1;
    return { edge: e, t: bestAlong * scale, point: bestP, dist: bestD };
  }

  /** Size of the component node i belongs to (cached). */
  componentSizes(): Map<number, number> {
    const m = new Map<number, number>();
    for (let i = 0; i < this.n; i++) m.set(this.comp[i], (m.get(this.comp[i]) ?? 0) + 1);
    return m;
  }

  name(e: number): { name: string | null; sign: string | null } {
    const nm = this.names[this.ename[e]];
    return nm ? { name: nm[0], sign: nm[1] } : { name: null, sign: null };
  }
}

function key(cx: number, cy: number): number {
  // cx, cy are small signed ints (lon/0.0025 ≈ -29700, lat/0.0025 ≈ 16300)
  return (cx + 100000) * 200000 + (cy + 100000);
}
