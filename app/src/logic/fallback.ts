/**
 * Fallback origin (spec "Map page" → First load 2): when location is denied, unavailable or outside NYC, pick a
 * random point near a cluster of venues with shows today and treat it like the user's location.
 *
 * Clusters: a venue plus every other venue with shows today within `radius` metres (straight line; ~a 10-minute
 * walk). Venues heading a cluster of 3+ are candidates (weighted by cluster size); with none, the biggest clusters
 * are used (quiet nights such as Dec 24). The point is the cluster's centroid moved up to `jitter` metres at random;
 * the map then snaps it onto the street graph so it sits on a street like a real location.
 */
import { meters, offset, type LonLat } from './geo';

export interface FallbackVenue {
  id: string;
  lon: number;
  lat: number;
}

export interface FallbackOptions {
  radius?: number;
  minCluster?: number;
  jitter?: number;
  /** Random numbers in [0, 1) — injectable for tests. */
  random?: () => number;
}

/** A random point near a cluster of `venues`, or null when there are none. */
export function fallbackPoint(venues: FallbackVenue[], opts: FallbackOptions = {}): LonLat | null {
  const { radius = 700, minCluster = 3, jitter = 140, random = Math.random } = opts;
  if (!venues.length) return null;
  const clusters = venues.map((v) => venues.filter((w) => meters([v.lon, v.lat], [w.lon, w.lat]) <= radius));
  const biggest = Math.max(...clusters.map((c) => c.length));
  const need = Math.min(minCluster, biggest);
  const cands = clusters.filter((c) => c.length >= need);
  const total = cands.reduce((s, c) => s + c.length, 0);
  let r = random() * total;
  let pick = cands[cands.length - 1];
  for (const c of cands) {
    r -= c.length;
    if (r < 0) { pick = c; break; }
  }
  const cx = pick.reduce((s, v) => s + v.lon, 0) / pick.length;
  const cy = pick.reduce((s, v) => s + v.lat, 0) / pick.length;
  const a = random() * Math.PI * 2, d = Math.sqrt(random()) * jitter;
  return offset([cx, cy], Math.cos(a) * d, Math.sin(a) * d);
}
