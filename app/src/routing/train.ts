// The spec's train rule: walk to a station entrance + 3 min wait + 1.8 min per stop + walk out from the exit
// station; one line, no transfers; offered only when the total is not slower than walking.
import { haversine, type LonLat } from './graph';
import { WALK_M_PER_MIN } from './astar';

export const WAIT_MIN = 3;
export const PER_STOP_MIN = 1.8;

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
  /** stop-to-stop slice of the route shape, in travel direction */
  tube: LonLat[];
}

/** Walking metres from `origin` to each point (null when unreachable). */
export type WalkMeters = (origin: LonLat, points: LonLat[]) => (number | null)[];

export interface TrainOptions {
  /** only stations whose centre is within this straight-line distance of an end are considered (default 1500 m) */
  radius?: number;
  /** at most this many nearest stations per end (default 8) */
  maxStations?: number;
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

/**
 * The fastest one-line subway trip from `from` to `to`, or null when there is none or it is slower than
 * `walkMinutes` (the walking time of the same trip).
 */
export function planTrain(data: SubwayData, from: LonLat, to: LonLat, walkMinutes: number, walk: WalkMeters,
  opts: TrainOptions = {}): TrainOption | null {
  const radius = opts.radius ?? 1500;
  const max = opts.maxStations ?? 8;
  const A = near(data.stations, from, radius, max);
  const B = near(data.stations, to, radius, max);
  if (!A.length || !B.length) return null;
  const aIds = new Set(A.map((s) => s.id));
  const bIds = new Set(B.map((s) => s.id));
  // only lines serving both ends matter
  const routes = data.routes.filter((r) => r.stops.some((s) => aIds.has(s)) && r.stops.some((s) => bIds.has(s)));
  if (!routes.length) return null;
  const inA = access(A, from, walk);
  const outB = access(B, to, walk);
  const byId = new Map(data.stations.map((s) => [s.id, s]));
  let best: TrainOption | null = null;
  for (const r of routes) {
    for (let ia = 0; ia < r.stops.length; ia++) {
      const wa = inA.get(r.stops[ia]);
      if (!wa) continue;
      for (let ib = 0; ib < r.stops.length; ib++) {
        if (ib === ia) continue;
        const wb = outB.get(r.stops[ib]);
        if (!wb) continue;
        const stops = Math.abs(ib - ia);
        const walkIn = wa.meters / WALK_M_PER_MIN;
        const walkOut = wb.meters / WALK_M_PER_MIN;
        const ride = WAIT_MIN + PER_STOP_MIN * stops;
        const total = walkIn + ride + walkOut;
        if (!best || total < best.minutes) {
          const sa = byId.get(r.stops[ia])!, sb = byId.get(r.stops[ib])!;
          const line = data.lines[r.ref];
          best = {
            ref: r.ref, colour: line?.colour ?? null, muted: line?.muted ?? null,
            from: { id: sa.id, name: sa.name, entrance: wa.entrance },
            to: { id: sb.id, name: sb.name, entrance: wb.entrance },
            stops, walkInMinutes: walkIn, rideMinutes: ride, walkOutMinutes: walkOut, minutes: total,
            tube: tubeSlice(r, ia, ib),
          };
        }
      }
    }
  }
  if (!best || best.minutes > walkMinutes) return null;
  return best;
}
