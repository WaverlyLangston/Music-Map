// Walking routes on the pedestrian graph: A* (haversine heuristic) for one route, a bounded Dijkstra for many.
import { haversine, type LonLat, type Snap, WalkGraph } from './graph';

export const WALK_M_PER_MIN = 80;

export interface Street {
  name: string | null;
  sign: string | null;
  meters: number;
  coords: LonLat[];
}

export interface Route {
  meters: number;
  minutes: number;
  coords: LonLat[];
  streets: Street[];
}

export interface RouteOptions {
  /** snap search radius in grid rings (~250 m each); default 6 */
  maxRings?: number;
}

export interface ManyOptions extends RouteOptions {
  /** stop searching beyond this walking distance (metres); unreached targets get null. Default 4000. */
  maxMeters?: number;
  /** include coords + streets for each target (default true) */
  geometry?: boolean;
}

/** Minimal binary heap keyed by number. */
class Heap {
  private k: number[] = [];
  private v: number[] = [];
  get size() { return this.k.length; }
  push(key: number, val: number) {
    const k = this.k, v = this.v;
    let i = k.length;
    k.push(key); v.push(val);
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (k[p] <= key) break;
      k[i] = k[p]; v[i] = v[p]; i = p;
    }
    k[i] = key; v[i] = val;
  }
  peekKey() { return this.k[0]; }
  pop(): number {
    const k = this.k, v = this.v;
    const top = v[0];
    const lk = k.pop()!, lv = v.pop()!;
    const n = k.length;
    if (n) {
      let i = 0;
      for (;;) {
        let c = 2 * i + 1;
        if (c >= n) break;
        if (c + 1 < n && k[c + 1] < k[c]) c++;
        if (k[c] >= lk) break;
        k[i] = k[c]; v[i] = v[c]; i = c;
      }
      k[i] = lk; v[i] = lv;
    }
    return top;
  }
}

/** Search state reused between queries (generation stamps avoid clearing big arrays). */
class State {
  gen = 0;
  stamp: Uint32Array;
  g: Float64Array;
  prev: Int32Array;
  done: Uint8Array;
  constructor(n: number) {
    this.stamp = new Uint32Array(n);
    this.g = new Float64Array(n);
    this.prev = new Int32Array(n);
    this.done = new Uint8Array(n);
  }
  next() { this.gen++; }
  get(i: number) { return this.stamp[i] === this.gen ? this.g[i] : Infinity; }
  isDone(i: number) { return this.stamp[i] === this.gen && this.done[i] === 1; }
  set(i: number, g: number, prev: number) {
    if (this.stamp[i] !== this.gen) { this.stamp[i] = this.gen; this.done[i] = 0; }
    this.g[i] = g; this.prev[i] = prev;
  }
}

const states = new WeakMap<WalkGraph, State>();
function stateFor(g: WalkGraph): State {
  let s = states.get(g);
  if (!s) { s = new State(g.n); states.set(g, s); }
  s.next();
  return s;
}

function seed(g: WalkGraph, st: State, heap: Heap, s: Snap, h: (i: number) => number) {
  const u = g.eu[s.edge], v = g.ev[s.edge];
  const cu = s.t, cv = g.elen[s.edge] - s.t;
  if (cu < st.get(u)) { st.set(u, cu, -1); heap.push(cu + h(u), u); }
  if (cv < st.get(v)) { st.set(v, cv, -1); heap.push(cv + h(v), v); }
}

/** Build a Route from the settled search tree ending at `end` (a node) then along the target edge. */
function assemble(g: WalkGraph, st: State, from: LonLat, to: LonLat, s0: Snap, s1: Snap, end: number): Route {
  // nodes/edges from the end back to a seed node
  const edges: number[] = [];
  let x = end;
  for (;;) {
    const e = st.prev[x];
    if (e < 0) break;
    edges.push(e);
    x = g.other(e, x);
  }
  edges.reverse();
  const startNode = x;
  const pieces: { e: number; a: number; b: number }[] = [];
  // from the origin snap to the start node along the origin edge
  pieces.push({ e: s0.edge, a: s0.t, b: startNode === g.eu[s0.edge] ? 0 : g.elen[s0.edge] });
  let cur = startNode;
  for (const e of edges) {
    const fwd = g.eu[e] === cur;
    pieces.push({ e, a: fwd ? 0 : g.elen[e], b: fwd ? g.elen[e] : 0 });
    cur = g.other(e, cur);
  }
  pieces.push({ e: s1.edge, a: cur === g.eu[s1.edge] ? 0 : g.elen[s1.edge], b: s1.t });
  return build(g, from, to, s0, s1, pieces);
}

function build(g: WalkGraph, from: LonLat, to: LonLat, s0: Snap, s1: Snap,
  pieces: { e: number; a: number; b: number }[]): Route {
  const streets: Street[] = [];
  const coords: LonLat[] = [];
  const push = (pts: LonLat[]) => {
    for (const p of pts) {
      const l = coords[coords.length - 1];
      if (!l || l[0] !== p[0] || l[1] !== p[1]) coords.push(p);
    }
  };
  let meters = 0;
  const lead = s0.dist, tail = s1.dist;
  if (lead > 1) push([from]);
  for (const pc of pieces) {
    const len = Math.abs(pc.b - pc.a);
    if (len < 0.01) continue;
    const pts = g.slice(pc.e, pc.a, pc.b);
    push(pts);
    meters += len;
    const nm = g.name(pc.e);
    const last = streets[streets.length - 1];
    if (last && last.name === nm.name) {
      last.meters += len;
      for (const p of pts.slice(1)) last.coords.push(p);
    } else {
      streets.push({ name: nm.name, sign: nm.sign, meters: len, coords: pts.slice() });
    }
  }
  if (!coords.length) push([s0.point, s1.point]);
  if (tail > 1) push([to]);
  meters += lead + tail;
  const merged = foldShortUnnamed(streets);
  for (const s of merged) s.meters = Math.round(s.meters);
  return { meters: Math.round(meters), minutes: meters / WALK_M_PER_MIN, coords, streets: merged };
}

/** Unnamed pieces shorter than this (crossing islands, joins between paths and streets) fold into a neighbour. */
export const FOLD_UNNAMED_M = 25;

function foldShortUnnamed(streets: Street[]): Street[] {
  const out: Street[] = [];
  for (const s of streets) {
    const last = out[out.length - 1];
    if (last && (last.name === s.name || (s.name === null && s.meters < FOLD_UNNAMED_M))) {
      last.meters += s.meters;
      for (const p of s.coords.slice(1)) last.coords.push(p);
    } else if (last && last.name === null && last.meters < FOLD_UNNAMED_M) {
      // a short unnamed piece before this street joins it
      s.meters += last.meters;
      s.coords = [...last.coords, ...s.coords.slice(1)];
      out[out.length - 1] = s;
    } else {
      out.push(s);
    }
  }
  // folding can make two pieces of the same street adjacent again
  const res: Street[] = [];
  for (const s of out) {
    const last = res[res.length - 1];
    if (last && last.name === s.name) {
      last.meters += s.meters;
      for (const p of s.coords.slice(1)) last.coords.push(p);
    } else res.push(s);
  }
  return res;
}

/** Same-edge case: walk straight along the shared edge. */
function sameEdge(g: WalkGraph, from: LonLat, to: LonLat, s0: Snap, s1: Snap): Route {
  return build(g, from, to, s0, s1, [{ e: s0.edge, a: s0.t, b: s1.t }]);
}

/** Walking route from `from` to `to` ([lon, lat]); null when no path. */
export function route(g: WalkGraph, from: LonLat, to: LonLat, opts: RouteOptions = {}): Route | null {
  const s0 = g.snap(from[0], from[1], opts.maxRings);
  if (!s0) return null;
  const comp = g.comp[g.eu[s0.edge]];
  const s1 = g.snap(to[0], to[1], opts.maxRings, comp);
  if (!s1) return null;
  const st = stateFor(g);
  const heap = new Heap();
  const [tx, ty] = s1.point;
  const h = (i: number) => haversine(g.lon[i], g.lat[i], tx, ty);
  let best = Infinity, bestEnd = -1;
  if (s0.edge === s1.edge) best = Math.abs(s1.t - s0.t); // straight along the shared edge; the search may beat it
  seed(g, st, heap, s0, h);
  const tu = g.eu[s1.edge], tv = g.ev[s1.edge];
  const tailU = s1.t, tailV = g.elen[s1.edge] - s1.t;
  while (heap.size) {
    if (heap.peekKey() >= best) break;
    const x = heap.pop();
    if (st.isDone(x)) continue;
    st.done[x] = 1;
    const gx = st.get(x);
    if (x === tu && gx + tailU < best) { best = gx + tailU; bestEnd = x; }
    if (x === tv && gx + tailV < best) { best = gx + tailV; bestEnd = x; }
    for (let k = g.adjStart[x]; k < g.adjStart[x + 1]; k++) {
      const e = g.adjEdge[k];
      const y = g.other(e, x);
      const ng = gx + g.elen[e];
      if (ng < st.get(y)) { st.set(y, ng, e); heap.push(ng + h(y), y); }
    }
  }
  if (bestEnd < 0) return s0.edge === s1.edge ? sameEdge(g, from, to, s0, s1) : null;
  return assemble(g, st, from, to, s0, s1, bestEnd);
}

/** Walking routes from one origin to many targets (one bounded Dijkstra); null for unreachable / too far. */
export function routeMany(g: WalkGraph, from: LonLat, targets: LonLat[], opts: ManyOptions = {}): (Route | null)[] {
  const maxMeters = opts.maxMeters ?? 4000;
  const geometry = opts.geometry ?? true;
  const s0 = g.snap(from[0], from[1], opts.maxRings);
  if (!s0) return targets.map(() => null);
  const comp = g.comp[g.eu[s0.edge]];
  const snaps = targets.map((t) => g.snap(t[0], t[1], opts.maxRings, comp));
  const want = new Set<number>();
  for (const s of snaps) if (s) { want.add(g.eu[s.edge]); want.add(g.ev[s.edge]); }
  const st = stateFor(g);
  const heap = new Heap();
  seed(g, st, heap, s0, () => 0);
  let left = want.size;
  while (heap.size && left > 0) {
    if (heap.peekKey() > maxMeters) break;
    const x = heap.pop();
    if (st.isDone(x)) continue;
    st.done[x] = 1;
    if (want.has(x)) left--;
    const gx = st.get(x);
    for (let k = g.adjStart[x]; k < g.adjStart[x + 1]; k++) {
      const e = g.adjEdge[k];
      const y = g.other(e, x);
      const ng = gx + g.elen[e];
      if (ng < st.get(y)) { st.set(y, ng, e); heap.push(ng, y); }
    }
  }
  return targets.map((to, i) => {
    const s1 = snaps[i];
    if (!s1) return null;
    const u = g.eu[s1.edge], v = g.ev[s1.edge];
    const du = st.isDone(u) ? st.get(u) + s1.t : Infinity;
    const dv = st.isDone(v) ? st.get(v) + g.elen[s1.edge] - s1.t : Infinity;
    const along = s0.edge === s1.edge ? Math.abs(s1.t - s0.t) : Infinity;
    const best = Math.min(du, dv, along);
    if (best === Infinity || best > maxMeters) return null;
    if (!geometry) {
      const meters = best + s0.dist + s1.dist;
      return { meters: Math.round(meters), minutes: meters / WALK_M_PER_MIN, coords: [], streets: [] };
    }
    let r: Route | null = null;
    if (along <= Math.min(du, dv)) r = sameEdge(g, from, to, s0, s1);
    else if (Math.min(du, dv) < Infinity) r = assemble(g, st, from, to, s0, s1, du <= dv ? u : v);
    return r;
  });
}
