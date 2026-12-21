/**
 * The map's zoom rule (docs/app/spec.md "Map page" → First load / Search bar), as pure functions.
 *
 * First load: sort today's shows by walking distance from the origin; fit the origin plus the venues of the nearest
 * 5, capped at about a 30-minute walk (2.4 km); if fewer than 3 fall inside the cap, widen just enough to include
 * the nearest 3; never closer than a few blocks (minimum span).
 *
 * Candidates are one per venue (its next show today), so "the nearest 5" are five different places on the map.
 * The camera itself (tilt, origin a third of the way down, card padding) is solved by the map engine from the
 * bounds returned here.
 */
import { M_PER_DEG_LAT, meters, mPerDegLon, type LonLat } from './geo';

export interface ZoomCandidate {
  id: string;
  lon: number;
  lat: number;
  /** Walking metres from the origin; null when unknown/unreachable (sorted after, by straight-line distance). */
  meters: number | null;
}

export interface ViewChoice {
  /** Chosen candidate ids, nearest first. */
  ids: string[];
  /** [[west, south], [east, north]] including the origin, at least `minSpanMeters` each way. */
  bounds: [LonLat, LonLat];
}

export interface ZoomRule {
  want: number;
  atLeast: number;
  capMeters: number;
  minSpanMeters: number;
}

/** want 3 since 2026-12-21 (Waverly: less on screen, more room for cards and routes; was 5). With want = atLeast the
 * view always holds exactly 3 when there are 3, reaching past the 2.4 km cap if it must. */
export const ZOOM_RULE: ZoomRule = { want: 3, atLeast: 3, capMeters: 2400, minSpanMeters: 450 };

/** Candidates sorted by walking distance (unknown distances last, by straight line). */
export function sortByWalk(origin: LonLat, cands: ZoomCandidate[]): ZoomCandidate[] {
  const key = (c: ZoomCandidate) => (c.meters != null ? c.meters : 1e7 + meters(origin, [c.lon, c.lat]));
  return [...cands].sort((a, b) => key(a) - key(b) || (a.id < b.id ? -1 : 1));
}

/** Bounding box of points, grown symmetrically so each side spans at least `minSpan` metres. */
export function boundsOf(points: LonLat[], minSpan: number): [LonLat, LonLat] {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
  for (const [x, y] of points) {
    w = Math.min(w, x); e = Math.max(e, x);
    s = Math.min(s, y); n = Math.max(n, y);
  }
  const cy = (s + n) / 2, cx = (w + e) / 2;
  const halfLon = minSpan / 2 / mPerDegLon(cy), halfLat = minSpan / 2 / M_PER_DEG_LAT;
  if (e - w < 2 * halfLon) { w = cx - halfLon; e = cx + halfLon; }
  if (n - s < 2 * halfLat) { s = cy - halfLat; n = cy + halfLat; }
  return [[w, s], [e, n]];
}

/** The first-load view from `origin`. */
export function firstView(origin: LonLat, cands: ZoomCandidate[], rule: ZoomRule = ZOOM_RULE): ViewChoice {
  const sorted = sortByWalk(origin, cands);
  let chosen = sorted.filter((c) => c.meters != null && c.meters <= rule.capMeters).slice(0, rule.want);
  if (chosen.length < rule.atLeast) chosen = sorted.slice(0, rule.atLeast);
  const pts: LonLat[] = [origin, ...chosen.map((c) => [c.lon, c.lat] as LonLat)];
  return { ids: chosen.map((c) => c.id), bounds: boundsOf(pts, rule.minSpanMeters) };
}

/** Width and height (metres) of a bounds box. */
export function spanOf(b: [LonLat, LonLat]): [number, number] {
  const cy = (b[0][1] + b[1][1]) / 2;
  return [(b[1][0] - b[0][0]) * mPerDegLon(cy), (b[1][1] - b[0][1]) * M_PER_DEG_LAT];
}

/**
 * After a search: keep the first-load view's span (`span` = [width, height] metres) centred on the new origin.
 * If that span would hold more than `want` shows, zoom in to the nearest `want` (the first-load rule); if it holds
 * none, fall back to the first-load rule too (so the composition is never empty when there are shows nearby).
 * If it holds fewer than `atLeast` (but some), widen it just enough to include the nearest `atLeast` — the same
 * "at least 3" rule as the first load (decision 2026-12-07, M8).
 */
export function searchView(origin: LonLat, cands: ZoomCandidate[], span: [number, number], rule: ZoomRule = ZOOM_RULE): ViewChoice {
  const hw = span[0] / 2 / mPerDegLon(origin[1]), hh = span[1] / 2 / M_PER_DEG_LAT;
  const inside = sortByWalk(origin, cands).filter((c) => Math.abs(c.lon - origin[0]) <= hw && Math.abs(c.lat - origin[1]) <= hh);
  if (inside.length > rule.want || inside.length === 0) return firstView(origin, cands, rule);
  const box: [LonLat, LonLat] = [[origin[0] - hw, origin[1] - hh], [origin[0] + hw, origin[1] + hh]];
  if (inside.length >= rule.atLeast) return { ids: inside.map((c) => c.id), bounds: box };
  // widen: the nearest `atLeast` by walking distance (the ones inside are among them unless a farther-looking
  // venue is a shorter walk — walking order wins, as on the first load)
  const chosen = sortByWalk(origin, cands).slice(0, rule.atLeast);
  const pts: LonLat[] = [box[0], box[1], ...chosen.map((c) => [c.lon, c.lat] as LonLat)];
  return { ids: chosen.map((c) => c.id), bounds: boundsOf(pts, rule.minSpanMeters) };
}
