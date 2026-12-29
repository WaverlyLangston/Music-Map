/**
 * Orb view placement (pure; Waverly, 2026-12-29). The main orb is the map's origin at (0,0,0); every venue with a show
 * that night is an orb around it.
 *
 * Distance: straight-line metres. Up to the 8th-nearest venue the scale is linear; beyond it, distances are pulled in
 * logarithmically, so a nearer venue is always nearer but space is never empty. Direction: random, seeded by night and
 * venue, so an orb keeps its spot. Of several random directions, the one that keeps orbs apart is taken.
 */
import { meters, type LonLat } from './geo';

export type Vec3 = [number, number, number];
export interface OrbSpot { id: string; meters: number; radius: number; pos: Vec3 }

/** The scale is set by this many of the nearest orbs. */
export const NEAR_COUNT = 8;
const R_MIN = 5; // clear of the main orb
const R_NEAR = 17; // the NEAR_COUNT-th nearest
const FAR = 11; // how fast distance grows beyond it
const MIN_SCALE_M = 400;
const CANDIDATES = 60;

/** Opening camera: where it looks from (yaw, pitch) and roughly how far out. */
export const HOME_YAW = 0.55;
export const HOME_PITCH = 0.3;
/** Close to the main orb, with events on every side: turning around finds them. */
export const HOME_DIST = 15;

export function dirOf(yaw: number, pitch: number): Vec3 {
  return [Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), Math.cos(yaw) * Math.cos(pitch)];
}

/** Metres that stand for R_NEAR: the distance of the NEAR_COUNT-th nearest venue. */
export function nearScale(dist: number[]): number {
  if (!dist.length) return MIN_SCALE_M;
  const s = [...dist].sort((a, b) => a - b);
  return Math.max(MIN_SCALE_M, s[Math.min(NEAR_COUNT, s.length) - 1]);
}

/** Metres → distance in space. Strictly increasing; linear up to `scale`, logarithmic beyond. */
export function orbRadius(m: number, scale: number): number {
  const x = m / scale;
  return x <= 1 ? R_MIN + (R_NEAR - R_MIN) * x : R_NEAR + FAR * Math.log(x);
}

function seeded(text: string): () => number {
  let h = 2166136261;
  for (let i = 0; i < text.length; i++) h = Math.imul(h ^ text.charCodeAt(i), 16777619);
  return () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const dot = (a: Vec3, b: Vec3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const FWD = dirOf(HOME_YAW, HOME_PITCH); // from the main orb towards the opening camera
const RIGHT: Vec3 = [Math.cos(HOME_YAW), 0, -Math.sin(HOME_YAW)];
const UP: Vec3 = [FWD[1] * RIGHT[2] - FWD[2] * RIGHT[1], FWD[2] * RIGHT[0] - FWD[0] * RIGHT[2], FWD[0] * RIGHT[1] - FWD[1] * RIGHT[0]];

/** Position on the opening screen (tangent units), or null beside / behind the camera. */
function openingView(p: Vec3): [number, number] | null {
  const depth = HOME_DIST - dot(p, FWD);
  return depth < 3 ? null : [dot(p, RIGHT) / depth, dot(p, UP) / depth];
}

export function placeOrbs(origin: LonLat, venues: { id: string; lon: number; lat: number }[], night: string): OrbSpot[] {
  const list = venues
    .map((v) => ({ id: v.id, m: meters(origin, [v.lon, v.lat]) }))
    .sort((a, b) => a.m - b.m || (a.id < b.id ? -1 : 1));
  const scale = nearScale(list.map((x) => x.m));
  const placed: OrbSpot[] = [];
  const views: ([number, number] | null)[] = [];
  for (const { id, m } of list) {
    const radius = orbRadius(m, scale);
    const rnd = seeded(`${night}|${id}`);
    let best: Vec3 | null = null;
    let bestScore = -Infinity;
    for (let c = 0; c < CANDIDATES; c++) {
      const y = 2 * rnd() - 1;
      const a = 2 * Math.PI * rnd();
      const h = Math.sqrt(1 - y * y);
      const p: Vec3 = [radius * h * Math.cos(a), radius * y, radius * h * Math.sin(a)];
      const view = openingView(p);
      let near = Infinity;
      let screen = view ? Math.hypot(view[0], view[1]) : Infinity; // clear of the main orb
      placed.forEach((q, i) => {
        near = Math.min(near, Math.hypot(p[0] - q.pos[0], p[1] - q.pos[1], p[2] - q.pos[2]));
        const w = views[i];
        if (view && w) screen = Math.min(screen, Math.hypot(view[0] - w[0], view[1] - w[1]));
      });
      const camera = Math.hypot(...([0, 1, 2].map((k) => p[k] - FWD[k] * HOME_DIST) as Vec3));
      const score = Math.min(near / 10, 1) * 2 + Math.min(screen / 0.12, 1) + Math.min(camera / 9, 1);
      if (score > bestScore + 1e-9) { bestScore = score; best = p; }
    }
    placed.push({ id, meters: m, radius, pos: best! });
    views.push(openingView(best!));
  }
  return placed;
}
