// Cross-street stubs for the Dusk map: the first ~28 m of every named street that meets a walking route, so the
// route reads as a walk past real corners. Computed in the worker on the walk graph (route coords pass through
// graph nodes exactly, so a node lookup by snapping is enough).
import { haversine, type LonLat, type WalkGraph } from './graph';

const RAD = Math.PI / 180;

/** Metres from p to the segment a–b (local equirectangular). */
function segDist(p: LonLat, a: LonLat, b: LonLat): number {
  const k = Math.cos(p[1] * RAD) * 111320;
  const ax = (a[0] - p[0]) * k, ay = (a[1] - p[1]) * 110540;
  const bx = (b[0] - p[0]) * k, by = (b[1] - p[1]) * 110540;
  const dx = bx - ax, dy = by - ay;
  const L = dx * dx + dy * dy;
  const t = L > 0 ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L)) : 0;
  const x = ax + t * dx, y = ay + t * dy;
  return Math.sqrt(x * x + y * y);
}

function distToLine(p: LonLat, line: LonLat[]): number {
  let d = Infinity;
  for (let i = 1; i < line.length; i++) d = Math.min(d, segDist(p, line[i - 1], line[i]));
  return d;
}

/** The polyline cut at `m` metres, and the point there (or the end). */
function along(pts: LonLat[], m: number): { cut: LonLat[]; at: LonLat } {
  const cut: LonLat[] = [pts[0]];
  let acc = 0;
  for (let i = 1; i < pts.length; i++) {
    const a = pts[i - 1], b = pts[i];
    const d = haversine(a[0], a[1], b[0], b[1]);
    if (acc + d >= m) {
      const f = d > 0 ? (m - acc) / d : 0;
      const at: LonLat = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
      cut.push(at);
      return { cut, at };
    }
    acc += d;
    cut.push(b);
  }
  return { cut, at: pts[pts.length - 1] };
}

/** Stubs (polylines starting on the route) of named streets crossing or meeting the route `coords`. */
export function crossStubs(g: WalkGraph, coords: LonLat[], stubLen = 28): LonLat[][] {
  if (coords.length < 2) return [];
  const nodes = new Set<number>();
  for (const p of coords) {
    const s = g.snap(p[0], p[1], 1);
    if (!s || s.dist > 0.8) continue;
    if (s.t < 0.8) nodes.add(g.eu[s.edge]);
    else if (g.elen[s.edge] - s.t < 0.8) nodes.add(g.ev[s.edge]);
  }
  const out: LonLat[][] = [];
  const seenEdge = new Set<number>();
  for (const x of nodes) {
    for (let k = g.adjStart[x]; k < g.adjStart[x + 1]; k++) {
      const e = g.adjEdge[k];
      if (seenEdge.has(e) || g.ename[e] === 0) continue;
      let pts = g.edgePoints(e);
      if (g.eu[e] !== x) pts = pts.reverse();
      const probe = along(pts, Math.min(6, g.plen[e] * 0.5)).at;
      if (distToLine(probe, coords) < 3) continue; // the route itself walks this edge
      seenEdge.add(e);
      out.push(along(pts, stubLen).cut);
    }
  }
  return out;
}
