/** Small geographic helpers for the map (pure, no map engine). */

export type LonLat = [number, number];

const R = 6371008.8;
const RAD = Math.PI / 180;
export const M_PER_DEG_LAT = 110540;

/** Great-circle metres between two points. */
export function meters(a: LonLat, b: LonLat): number {
  const p1 = a[1] * RAD, p2 = b[1] * RAD;
  const dp = p2 - p1, dl = (b[0] - a[0]) * RAD;
  const h = Math.sin(dp / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin(dl / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}

/** Metres per degree of longitude at a latitude. */
export function mPerDegLon(lat: number): number {
  return 111320 * Math.cos(lat * RAD);
}

/** Move a point by dx metres east and dy metres north. */
export function offset(p: LonLat, dx: number, dy: number): LonLat {
  return [p[0] + dx / mPerDegLon(p[1]), p[1] + dy / M_PER_DEG_LAT];
}

/**
 * The five boroughs, roughly (the Hudson, the Kills and the Nassau/Westchester lines matter; the coast is loose).
 * Used only to decide whether a device location counts as "in NYC".
 */
const NYC: LonLat[] = [
  [-74.262, 40.496], [-74.25, 40.53], [-74.226, 40.56], [-74.208, 40.6], [-74.202, 40.632], [-74.18, 40.643],
  [-74.07, 40.648], [-74.045, 40.69], [-74.025, 40.705], [-74.017, 40.75], [-73.99, 40.78], [-73.962, 40.83],
  [-73.94, 40.86], [-73.918, 40.905], [-73.911, 40.917], [-73.86, 40.906], [-73.81, 40.885], [-73.75, 40.87],
  [-73.76, 40.81], [-73.7, 40.755], [-73.727, 40.722], [-73.725, 40.652], [-73.74, 40.595], [-73.73, 40.585],
  [-73.94, 40.535], [-74.03, 40.535], [-74.13, 40.52], [-74.25, 40.485],
];

/** Point-in-polygon (ray casting). */
export function inPolygon(p: LonLat, poly: LonLat[]): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if (yi > p[1] !== yj > p[1] && p[0] < ((xj - xi) * (p[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

/** Is the point inside the five boroughs (approximately)? */
export function inNYC(p: LonLat): boolean {
  return inPolygon(p, NYC);
}
