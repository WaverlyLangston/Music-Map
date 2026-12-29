/**
 * Train line labels (the round "R", "Q", "6" at each end of a subway tube): how big they are at a zoom, and where they
 * go so that none lies on another. Pure, no map engine (Waverly, 2026-12-29: smaller, shrinking faster when zooming
 * in, never overlapping).
 */
import type { Pt } from './layout';

/** Diameter (CSS px) when the route is first drawn (was a fixed 23), and the smallest it gets. */
export const BADGE_PX = 15;
export const BADGE_MIN_PX = 8;
/** The station opening under a label, flat on the street (was a fixed 34): first size and smallest size. */
export const OPENING_PX = 22;
export const OPENING_MIN_PX = 13;
/** Labels start shrinking here even when a route is first drawn closer in than this. */
const CLOSE_ZOOM = 15;
/** Size lost per zoom level: 2^-0.5, so two levels in is half the size. */
const RATE = 0.5;

/** Share of the first size at `zoom`, for a route first drawn at `first`. */
export function badgeScale(zoom: number, first: number): number {
  return 2 ** (-RATE * Math.max(0, zoom - Math.min(first, CLOSE_ZOOM)));
}
export const badgePx = (zoom: number, first: number) => Math.max(BADGE_MIN_PX, BADGE_PX * badgeScale(zoom, first));
export const openingPx = (zoom: number, first: number) => Math.max(OPENING_MIN_PX, OPENING_PX * badgeScale(zoom, first));

export interface Badge {
  ref: string;
  /** wanted centre on screen */
  at: Pt;
}
export interface Obstacle {
  at: Pt;
  r: number;
}

/** Gap kept between two labels, px. */
const GAP = 1.5;

/**
 * Centres for labels `d` px across: each as near its wanted spot as it goes without touching another label or an
 * obstacle (venue dots, the user). Two of the same line that would touch become one (null = not drawn). Labels never
 * overlap each other; an obstacle may still be touched when there is no room.
 */
export function spreadBadges(badges: Badge[], d: number, obstacles: Obstacle[] = []): (Pt | null)[] {
  const out: (Pt | null)[] = badges.map((b) => [b.at[0], b.at[1]]);
  const need = d + GAP;
  badges.forEach((b, i) => {
    if (badges.slice(0, i).some((a, j) => out[j] && a.ref === b.ref && Math.hypot(a.at[0] - b.at[0], a.at[1] - b.at[1]) < need)) out[i] = null;
  });
  const live = out.map((_, i) => i).filter((i) => out[i]);
  for (let pass = 0; pass < 60; pass++) {
    let moved = false;
    // obstacles first, so the last word in a pass is that labels don't touch each other
    if (pass < 30) for (const i of live) for (const o of obstacles) {
      const p = out[i]!;
      const dx = p[0] - o.at[0], dy = p[1] - o.at[1], L = Math.hypot(dx, dy), min = d / 2 + o.r;
      if (L >= min - 0.01) continue;
      const [ux, uy] = L > 0.5 ? [dx / L, dy / L] : [0, -1];
      p[0] = o.at[0] + ux * min; p[1] = o.at[1] + uy * min;
      moved = true;
    }
    for (let a = 0; a < live.length; a++) for (let b = a + 1; b < live.length; b++) {
      const p = out[live[a]]!, q = out[live[b]]!;
      const dx = q[0] - p[0], dy = q[1] - p[1], L = Math.hypot(dx, dy);
      if (L >= need - 0.01) continue;
      // lines at one station stand side by side
      const [ux, uy] = L > 0.5 ? [dx / L, dy / L] : [1, 0];
      const push = (need - L) / 2 + 0.01;
      p[0] -= ux * push; p[1] -= uy * push; q[0] += ux * push; q[1] += uy * push;
      moved = true;
    }
    if (!moved) break;
  }
  return out;
}
