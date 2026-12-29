/**
 * Which way is up on the map, in one place. Manhattan's avenues run 29° east of north, so a view turned 29° clockwise
 * shows the island straight up and down (Waverly, 2026-12-29, a trial). **0 brings the north-up map back.**
 * `?bearing=15` in the address tries another turn without changing anything for others.
 */
import { offset, type LonLat } from '../logic/geo';

const DEFAULT_BEARING = 29;

function fromAddress(): number | null {
  const v = typeof location !== 'undefined' ? new URLSearchParams(location.search).get('bearing') : null;
  const n = v == null || v.trim() === '' ? NaN : Number(v);
  return Number.isFinite(n) && Math.abs(n) <= 180 ? n : null;
}

/** Degrees clockwise from north. */
export const BEARING = fromAddress() ?? DEFAULT_BEARING;
export const BEARING_COS = Math.cos((BEARING * Math.PI) / 180);
export const BEARING_SIN = Math.sin((BEARING * Math.PI) / 180);

/** Move a point by metres to the right and up as the map is seen (east and north when north is up). */
export function screenOffset(p: LonLat, right: number, up: number): LonLat {
  return offset(p, right * BEARING_COS + up * BEARING_SIN, up * BEARING_COS - right * BEARING_SIN);
}

/** Is `a` higher on the map than `b`? */
export function isAbove(a: LonLat, b: LonLat): boolean {
  const east = (a[0] - b[0]) * Math.cos((b[1] * Math.PI) / 180), north = a[1] - b[1];
  return north * BEARING_COS + east * BEARING_SIN >= 0;
}
