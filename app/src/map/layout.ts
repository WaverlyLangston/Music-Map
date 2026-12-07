/**
 * Screen-space placement for the Dusk cards and street signs.
 *
 * Everything already drawn (routes, stubs, pipes, shafts, line circles, dots, signs, other cards, UI chrome) is
 * rasterised into a coarse occupancy grid; each card then searches positions around its venue (16 directions ×
 * growing gaps) for the cheapest spot — overlap is expensive, a long leader costs a little — so cards sit close to
 * their dot without covering anything when there is room.
 */

export type Pt = [number, number];

/** 0 = free, 1 = soft (map drawing: avoid), 2 = hard (UI chrome, off-screen: never). */
export class Occupancy {
  readonly cols: number;
  readonly rows: number;
  readonly g: Uint8Array;

  constructor(readonly w: number, readonly h: number, readonly cell = 4) {
    this.cols = Math.ceil(w / cell);
    this.rows = Math.ceil(h / cell);
    this.g = new Uint8Array(this.cols * this.rows);
  }

  private set(cx: number, cy: number, v: number) {
    if (cx < 0 || cy < 0 || cx >= this.cols || cy >= this.rows) return;
    const i = cy * this.cols + cx;
    if (this.g[i] < v) this.g[i] = v;
  }

  markRect(x0: number, y0: number, x1: number, y1: number, v = 1): void {
    const c = this.cell;
    for (let cy = Math.floor(y0 / c); cy <= Math.floor(y1 / c); cy++)
      for (let cx = Math.floor(x0 / c); cx <= Math.floor(x1 / c); cx++) this.set(cx, cy, v);
  }

  markCircle(x: number, y: number, r: number, v = 1): void {
    const c = this.cell;
    for (let cy = Math.floor((y - r) / c); cy <= Math.floor((y + r) / c); cy++)
      for (let cx = Math.floor((x - r) / c); cx <= Math.floor((x + r) / c); cx++) {
        const px = (cx + 0.5) * c, py = (cy + 0.5) * c;
        if ((px - x) ** 2 + (py - y) ** 2 <= (r + c * 0.71) ** 2) this.set(cx, cy, v);
      }
  }

  /** A polyline with half-width `r` (px). */
  markLine(pts: Pt[], r: number, v = 1): void {
    const step = Math.max(1.5, this.cell / 2);
    for (let i = 0; i < pts.length; i++) {
      if (i === 0) { this.markCircle(pts[0][0], pts[0][1], r, v); continue; }
      const [ax, ay] = pts[i - 1], [bx, by] = pts[i];
      const L = Math.hypot(bx - ax, by - ay);
      if (L > 4000) continue; // degenerate projection
      const n = Math.max(1, Math.ceil(L / step));
      for (let k = 1; k <= n; k++) this.markCircle(ax + ((bx - ax) * k) / n, ay + ((by - ay) * k) / n, r, v);
    }
  }

  /** A rectangle of size w×h centred at (x, y), rotated by `angle` radians. */
  markRotRect(x: number, y: number, w: number, h: number, angle: number, v = 1): void {
    const ca = Math.cos(angle), sa = Math.sin(angle);
    for (let u = -w / 2; u <= w / 2; u += 2) for (let t = -h / 2; t <= h / 2; t += 2) {
      const px = x + u * ca - t * sa, py = y + u * sa + t * ca;
      this.set(Math.floor(px / this.cell), Math.floor(py / this.cell), v);
    }
  }

  /** Cost of covering a rectangle: soft cells 1 each, hard cells / outside the screen 40 each. */
  costRect(x0: number, y0: number, x1: number, y1: number): number {
    const c = this.cell;
    let s = 0;
    for (let cy = Math.floor(y0 / c); cy <= Math.floor((y1 - 0.01) / c); cy++)
      for (let cx = Math.floor(x0 / c); cx <= Math.floor((x1 - 0.01) / c); cx++) {
        if (cx < 0 || cy < 0 || cx >= this.cols || cy >= this.rows) { s += 40; continue; }
        const v = this.g[cy * this.cols + cx];
        s += v === 2 ? 40 : v;
      }
    return s;
  }

  costRotRect(x: number, y: number, w: number, h: number, angle: number): number {
    const ca = Math.cos(angle), sa = Math.sin(angle);
    let s = 0;
    for (let u = -w / 2; u <= w / 2; u += 3) for (let t = -h / 2; t <= h / 2; t += 3) {
      const px = x + u * ca - t * sa, py = y + u * sa + t * ca;
      const cx = Math.floor(px / this.cell), cy = Math.floor(py / this.cell);
      if (cx < 0 || cy < 0 || cx >= this.cols || cy >= this.rows) { s += 40; continue; }
      const v = this.g[cy * this.cols + cx];
      s += v === 2 ? 40 : v;
    }
    return s;
  }

  /** Occupied cells crossed by a segment (excluding the first `skip` px). */
  costSegment(a: Pt, b: Pt, skip = 0): number {
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (L <= skip) return 0;
    const n = Math.ceil((L - skip) / this.cell);
    let s = 0;
    for (let k = 0; k <= n; k++) {
      const f = (skip + ((L - skip) * k) / Math.max(1, n)) / L;
      const cx = Math.floor((a[0] + (b[0] - a[0]) * f) / this.cell), cy = Math.floor((a[1] + (b[1] - a[1]) * f) / this.cell);
      if (cx < 0 || cy < 0 || cx >= this.cols || cy >= this.rows) continue;
      s += this.g[cy * this.cols + cx] ? 1 : 0;
    }
    return s;
  }
}

export interface CardPlacement {
  /** top-left of the card */
  x: number;
  y: number;
  /** leader from the dot edge to the card edge */
  leader: [Pt, Pt];
  cost: number;
}

/** Nearest point of a rectangle to p. */
function nearestOnRect(p: Pt, x0: number, y0: number, x1: number, y1: number): Pt {
  return [Math.max(x0, Math.min(x1, p[0])), Math.max(y0, Math.min(y1, p[1]))];
}

const DIRS = 16;
const GAPS = [12, 20, 30, 44, 60, 80, 104, 132];

/** Best spot for a w×h card around `anchor` (the venue dot), given what is already on screen. */
export function placeCard(occ: Occupancy, anchor: Pt, w: number, h: number, dotR = 8): CardPlacement {
  let best: CardPlacement | null = null;
  for (const gap of GAPS) {
    for (let k = 0; k < DIRS; k++) {
      const a = (k / DIRS) * Math.PI * 2 - Math.PI / 2; // start straight up
      const ux = Math.cos(a), uy = Math.sin(a);
      const support = Math.abs(ux) * (w / 2) + Math.abs(uy) * (h / 2);
      const cx = anchor[0] + ux * (dotR + gap + support), cy = anchor[1] + uy * (dotR + gap + support);
      const x0 = cx - w / 2, y0 = cy - h / 2, x1 = cx + w / 2, y1 = cy + h / 2;
      const cover = occ.costRect(x0 - 3, y0 - 3, x1 + 3, y1 + 3);
      const end = nearestOnRect(anchor, x0, y0, x1, y1);
      const len = Math.hypot(end[0] - anchor[0], end[1] - anchor[1]);
      const start: Pt = [anchor[0] + ((end[0] - anchor[0]) / (len || 1)) * dotR, anchor[1] + ((end[1] - anchor[1]) / (len || 1)) * dotR];
      const cross = occ.costSegment(start, end, 2);
      // prefer cards above / beside their dot (they read like labels), and short leaders
      const below = uy > 0.5 ? 2 : 0;
      const cost = cover * 12 + cross * 8 + gap * 0.25 + below;
      if (!best || cost < best.cost) best = { x: x0, y: y0, leader: [start, end], cost };
    }
    if (best && best.cost < 6) break; // free spot close by: good enough, keep leaders short
  }
  return best!;
}
