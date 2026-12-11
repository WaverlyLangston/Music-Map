// The spec's train rule: walk to a station entrance + 3 min wait + 1.8 min per stop (+ 4 min per change of line,
// at most two changes) + walk out from the exit station. In the composition it is offered only when not slower than
// walking; a tapped venue always gets one (Waverly, 2026-12-11).
import { haversine, type LonLat } from './graph';
import { WALK_M_PER_MIN } from './astar';

export const WAIT_MIN = 3;
export const PER_STOP_MIN = 1.8;
/** Changing lines inside a station: walk between platforms + wait for the next train. */
export const TRANSFER_MIN = 4;
export const MAX_TRANSFERS = 2;

export interface SubwayStation {
  id: string;
  name: string;
  lat: number;
  lon: number;
  lines: string[];
  entrances: LonLat[];
}

export interface SubwayRoute {
  ref: string;
  stops: string[];
  coords: LonLat[];
  stopIdx: number[];
}

export interface SubwayData {
  lines: Record<string, { colour: string; muted: string }>;
  stations: SubwayStation[];
  routes: SubwayRoute[];
}

export interface TrainOption {
  ref: string;
  colour: string | null;
  muted: string | null;
  from: { id: string; name: string; entrance: LonLat };
  to: { id: string; name: string; entrance: LonLat };
  stops: number;
  walkInMinutes: number;
  rideMinutes: number;
  walkOutMinutes: number;
  minutes: number;
  /** first leg's stop-to-stop slice (legacy; draw `legs`) */
  tube: LonLat[];
  /** one per line ridden, in order (a change of line at a station between them) */
  legs: TrainLeg[];
  /** slower than walking (only returned with `always`) */
  slower: boolean;
}

/** Walking metres from `origin` to each point (null when unreachable). */
export type WalkMeters = (origin: LonLat, points: LonLat[]) => (number | null)[];

export interface TrainOptions {
  /** only stations whose centre is within this straight-line distance of an end are considered (default 1500 m) */
  radius?: number;
  /** at most this many nearest stations per end (default 8) */
  maxStations?: number;
  /** return the fastest trip even when it is slower than walking (marked `slower`) */
  always?: boolean;
}

function near(stations: SubwayStation[], p: LonLat, radius: number, max: number) {
  return stations
    .map((s) => ({ s, d: haversine(p[0], p[1], s.lon, s.lat) }))
    .filter((x) => x.d <= radius)
    .sort((a, b) => a.d - b.d)
    .slice(0, max)
    .map((x) => x.s);
}

/** Best walk distance from `p` to one of each station's entrances (the station point when it has none). */
function access(stations: SubwayStation[], p: LonLat, walk: WalkMeters) {
  const pts: LonLat[] = [];
  const owner: number[] = [];
  stations.forEach((s, i) => {
    const ents = s.entrances.length ? s.entrances : [[s.lon, s.lat] as LonLat];
    for (const e of ents) { pts.push(e); owner.push(i); }
  });
  const m = pts.length ? walk(p, pts) : [];
  const best = new Map<string, { meters: number; entrance: LonLat }>();
  m.forEach((d, k) => {
    if (d == null) return;
    const s = stations[owner[k]];
    const cur = best.get(s.id);
    if (!cur || d < cur.meters) best.set(s.id, { meters: d, entrance: pts[k] });
  });
  return best;
}

/** Slice of a route shape between two stop indexes (inclusive), reversed when travelling backwards. */
export function tubeSlice(r: SubwayRoute, ia: number, ib: number): LonLat[] {
  const a = r.stopIdx[ia], b = r.stopIdx[ib];
  const s = r.coords.slice(Math.min(a, b), Math.max(a, b) + 1);
  return a <= b ? s : s.reverse();
}

export interface TrainLeg {
  ref: string;
  colour: string | null;
  muted: string | null;
  from: { id: string; name: string };
  to: { id: string; name: string };
  stops: number;
  /** stop-to-stop slice of the route shape, in travel direction */
  tube: LonLat[];
}

/**
 * The fastest subway trip from `from` to `to` with at most MAX_TRANSFERS changes between lines at one station
 * (a station complex is one station in subway.json), or null when there is none. Timing: walk in + 3 min wait +
 * 1.8 min per stop + TRANSFER_MIN per change + walk out. By default null when slower than `walkMinutes`;
 * with `opts.always` the trip is returned anyway, marked `slower`.
 */
export function planTrain(data: SubwayData, from: LonLat, to: LonLat, walkMinutes: number, walk: WalkMeters,
  opts: TrainOptions = {}): TrainOption | null {
  const radius = opts.radius ?? 1500;
  const max = opts.maxStations ?? 8;
  const A = near(data.stations, from, radius, max);
  const B = near(data.stations, to, radius, max);
  if (!A.length || !B.length) return null;
  const inA = access(A, from, walk);
  const outB = access(B, to, walk);
  if (!inA.size || !outB.size) return null;
  const byId = new Map(data.stations.map((s) => [s.id, s]));
  // routes serving each station (for transfers)
  const at = new Map<string, [number, number][]>();
  data.routes.forEach((r, ri) => r.stops.forEach((sid, si) => {
    const l = at.get(sid);
    if (l) l.push([ri, si]); else at.set(sid, [[ri, si]]);
  }));

  // Dijkstra over (route, stop, transfers used). Small graph (a few thousand states).
  const T = MAX_TRANSFERS + 1;
  const key = (ri: number, si: number, t: number) => (ri * 4096 + si) * T + t;
  const dist = new Map<number, number>();
  const prev = new Map<number, number>(); // state -> previous state (-1: boarded from the street)
  const heap: [number, number][] = []; // [cost, key]
  const push = (c: number, k: number, from: number) => {
    const d = dist.get(k);
    if (d != null && d <= c) return;
    dist.set(k, c);
    prev.set(k, from);
    heap.push([c, k]);
    let i = heap.length - 1;
    while (i > 0) { const pI = (i - 1) >> 1; if (heap[pI][0] <= heap[i][0]) break; [heap[pI], heap[i]] = [heap[i], heap[pI]]; i = pI; }
  };
  const pop = (): [number, number] | undefined => {
    const top = heap[0];
    const last = heap.pop()!;
    if (heap.length) {
      heap[0] = last;
      let i = 0;
      for (;;) {
        const l = 2 * i + 1, r = l + 1;
        let m = i;
        if (l < heap.length && heap[l][0] < heap[m][0]) m = l;
        if (r < heap.length && heap[r][0] < heap[m][0]) m = r;
        if (m === i) break;
        [heap[m], heap[i]] = [heap[i], heap[m]];
        i = m;
      }
    }
    return top;
  };
  for (const [sid, w] of inA) {
    for (const [ri, si] of at.get(sid) ?? []) push(w.meters / WALK_M_PER_MIN + WAIT_MIN, key(ri, si, 0), -1);
  }
  let best: { cost: number; k: number } | null = null;
  const boarded = new Map<number, number>(); // key -> stop index boarded on this leg (to require >= 1 stop)
  while (heap.length) {
    const [c, k] = pop()!;
    if (c !== dist.get(k)) continue;
    if (best && c >= best.cost) break;
    const t = k % T, rs = (k - t) / T, ri = Math.floor(rs / 4096), si = rs % 4096;
    const r = data.routes[ri];
    const sid = r.stops[si];
    const p = prev.get(k)!;
    const legStart = p === -1 || Math.floor(((p - (p % T)) / T) / 4096) !== ri ? si : boarded.get(p)!;
    boarded.set(k, legStart);
    // arrive (only after riding at least one stop on this leg)
    const out = outB.get(sid);
    if (out && legStart !== si) {
      const total = c + out.meters / WALK_M_PER_MIN;
      if (!best || total < best.cost) best = { cost: total, k };
    }
    for (const sj of [si - 1, si + 1]) if (sj >= 0 && sj < r.stops.length) push(c + PER_STOP_MIN, key(ri, sj, t), k);
    if (t < MAX_TRANSFERS && legStart !== si) {
      for (const [rj, sk] of at.get(sid) ?? []) if (rj !== ri) push(c + TRANSFER_MIN, key(rj, sk, t + 1), k);
    }
  }
  if (!best) return null;

  // walk back to legs
  const chain: { ri: number; si: number }[] = [];
  for (let k = best.k; k !== -1; k = prev.get(k)!) {
    const t = k % T, rs = (k - t) / T;
    chain.push({ ri: Math.floor(rs / 4096), si: rs % 4096 });
  }
  chain.reverse();
  const legs: TrainLeg[] = [];
  let a = 0;
  for (let i = 1; i <= chain.length; i++) {
    if (i === chain.length || chain[i].ri !== chain[a].ri) {
      const r = data.routes[chain[a].ri];
      const ia = chain[a].si, ib = chain[i - 1].si;
      if (ia !== ib) {
        const line = data.lines[r.ref];
        const sa = byId.get(r.stops[ia])!, sb = byId.get(r.stops[ib])!;
        legs.push({ ref: r.ref, colour: line?.colour ?? null, muted: line?.muted ?? null, from: { id: sa.id, name: sa.name }, to: { id: sb.id, name: sb.name }, stops: Math.abs(ib - ia), tube: tubeSlice(r, ia, ib) });
      }
      a = i;
    }
  }
  if (!legs.length) return null;
  const first = legs[0], last = legs[legs.length - 1];
  const wa = inA.get(first.from.id)!, wb = outB.get(last.to.id)!;
  const walkIn = wa.meters / WALK_M_PER_MIN, walkOut = wb.meters / WALK_M_PER_MIN;
  const stops = legs.reduce((n, l) => n + l.stops, 0);
  const ride = WAIT_MIN + PER_STOP_MIN * stops + TRANSFER_MIN * (legs.length - 1);
  const minutes = walkIn + ride + walkOut;
  const slower = minutes > walkMinutes;
  if (slower && !opts.always) return null;
  return {
    ref: first.ref, colour: first.colour, muted: first.muted,
    from: { ...first.from, entrance: wa.entrance },
    to: { ...last.to, entrance: wb.entrance },
    stops, walkInMinutes: walkIn, rideMinutes: ride, walkOutMinutes: walkOut, minutes,
    tube: first.tube, legs, slower,
  };
}
