/**
 * Screen-space placement for the Dusk cards and street signs.
 *
 * Everything already drawn (routes, stubs, pipes, shafts, line circles, dots, signs, other cards, UI chrome) is
 * rasterised into a coarse occupancy grid; each card then scores every grid position within reach of its venue
 * (summed-area table, so covering costs are O(1)) — overlap is expensive, leader length and leaders crossing drawn
 * things cost too — so cards sit next to their dot without covering anything when there is room. Several placement
 * orders plus two re-placement passes pick the cheapest set.
 */

export type Pt = [number, number];

/**
 * 0 = free, 1 = soft (map drawing: avoid), 3 = firm (tubes: avoid strongly), 2 = hard (UI chrome, routes, composition
 * dots, other cards, off-screen: never). A cell keeps its strongest mark (hard > firm > soft).
 */
export const FIRM = 3;
const RANK = [0, 1, 3, 2];
/** Covering cost per cell of a mark. */
const weight = (v: number) => (v === 2 ? 40 : v === FIRM ? 10 : v);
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
    if (RANK[this.g[i]] < RANK[v]) this.g[i] = v;
  }

  clone(): Occupancy {
    const o = new Occupancy(this.w, this.h, this.cell);
    o.g.set(this.g);
    return o;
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

  /** Cost of covering a rectangle: soft cells 1 each, firm 10, hard cells / outside the screen 40 each. */
  costRect(x0: number, y0: number, x1: number, y1: number): number {
    const c = this.cell;
    let s = 0;
    for (let cy = Math.floor(y0 / c); cy <= Math.floor((y1 - 0.01) / c); cy++)
      for (let cx = Math.floor(x0 / c); cx <= Math.floor((x1 - 0.01) / c); cx++) {
        if (cx < 0 || cy < 0 || cx >= this.cols || cy >= this.rows) { s += 40; continue; }
        const v = this.g[cy * this.cols + cx];
        s += weight(v);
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
      s += weight(v);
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

/** Summed-area table of cell costs (soft 1, hard 40), for O(1) rectangle costs. */
function integral(occ: Occupancy): Float64Array {
  const C = occ.cols + 1;
  const I = new Float64Array(C * (occ.rows + 1));
  for (let y = 0; y < occ.rows; y++) {
    let row = 0;
    for (let x = 0; x < occ.cols; x++) {
      const v = occ.g[y * occ.cols + x];
      row += weight(v);
      I[(y + 1) * C + x + 1] = I[y * C + x + 1] + row;
    }
  }
  return I;
}

/** Leader length (px) beyond which a card is not considered. */
const MAX_LEAD = 240;
/** Cost per px of leader: cards hug their dot unless that covers something. */
const LEAD_COST = 0.45;
/** Cost per drawn cell a leader crosses (routes, tubes, other leaders). */
const LEAD_CROSS = 18;

/**
 * Best spot for a w×h card near `anchor` (the venue dot), given what is already on screen. Every position on the
 * occupancy grid within MAX_LEAD of the dot is scored: covering soft cells (routes, stubs, tubes, signs, dots) costs
 * 12 each and hard cells (UI chrome, other cards, the screen edge) 480; a leader crossing drawn cells LEAD_CROSS each; and
 * the leader's length LEAD_COST per px — so cards sit right next to their dot whenever there is room.
 */
export function placeCard(occ: Occupancy, anchor: Pt, w: number, h: number, dotR = 8): CardPlacement {
  const I = integral(occ);
  const C = occ.cols + 1, c = occ.cell;
  const M = 3; // breathing room around the card
  const rectCost = (x0: number, y0: number, x1: number, y1: number) => {
    const cx0 = Math.max(0, Math.floor(x0 / c)), cy0 = Math.max(0, Math.floor(y0 / c));
    const cx1 = Math.min(occ.cols, Math.ceil(x1 / c)), cy1 = Math.min(occ.rows, Math.ceil(y1 / c));
    if (cx1 <= cx0 || cy1 <= cy0) return 0;
    return I[cy1 * C + cx1] - I[cy0 * C + cx1] - I[cy1 * C + cx0] + I[cy0 * C + cx0];
  };
  let best: CardPlacement | null = null;
  const xs0 = Math.max(4, Math.floor((anchor[0] - MAX_LEAD - w) / c) * c), xs1 = Math.min(occ.w - 4 - w, anchor[0] + MAX_LEAD);
  const ys0 = Math.max(4, Math.floor((anchor[1] - MAX_LEAD - h) / c) * c), ys1 = Math.min(occ.h - 4 - h, anchor[1] + MAX_LEAD);
  for (let y0 = ys0; y0 <= ys1; y0 += c) {
    for (let x0 = xs0; x0 <= xs1; x0 += c) {
      const x1 = x0 + w, y1 = y0 + h;
      const end = nearestOnRect(anchor, x0, y0, x1, y1);
      const len = Math.hypot(end[0] - anchor[0], end[1] - anchor[1]);
      if (len < dotR + 4 || len > MAX_LEAD) continue; // never on the dot itself
      const below = y0 > anchor[1] ? 3 : 0; // read like labels: above / beside the dot preferred
      let cost = rectCost(x0 - M, y0 - M, x1 + M, y1 + M) * 12 + (len - dotR) * LEAD_COST + below;
      if (best && cost >= best.cost) continue;
      const start: Pt = [anchor[0] + ((end[0] - anchor[0]) / len) * dotR, anchor[1] + ((end[1] - anchor[1]) / len) * dotR];
      cost += occ.costSegment(start, end, 2) * LEAD_CROSS;
      if (!best || cost < best.cost) best = { x: x0, y: y0, leader: [start, end], cost };
    }
  }
  if (best) return best;
  // nowhere on screen within reach (tiny viewport): straight above the dot
  const x0 = Math.max(4, Math.min(occ.w - 4 - w, anchor[0] - w / 2)), y0 = anchor[1] - dotR - 12 - h;
  const end = nearestOnRect(anchor, x0, y0, x0 + w, y0 + h);
  return { x: x0, y: y0, leader: [[anchor[0], anchor[1] - dotR], end], cost: Infinity };
}

export interface CardSpec {
  anchor: Pt;
  w: number;
  h: number;
  dotR: number;
}

/**
 * Place several cards: each is placed greedily (later cards avoid earlier ones), and a few placement orders are
 * tried — given order, reverse, cards nearest the screen edge first, and some fixed shuffles — keeping the order
 * with the lowest total cost. `occ` is marked with the winning cards and leaders. Returns placements in input order.
 */
export function placeCards(occ: Occupancy, specs: CardSpec[]): CardPlacement[] {
  const n = specs.length;
  if (!n) return [];
  const idx = specs.map((_, i) => i);
  const edge = (i: number) => {
    const [x, y] = specs[i].anchor;
    return Math.min(x, occ.w - x, y, occ.h - y);
  };
  const orders: number[][] = [idx, [...idx].reverse(), [...idx].sort((a, b) => edge(a) - edge(b))];
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let k = 0; k < (n > 2 ? 5 : 0); k++) {
    const o = [...idx];
    for (let i = n - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; }
    orders.push(o);
  }
  let best: { total: number; res: CardPlacement[]; occ: Occupancy } | null = null;
  const seen = new Set<string>();
  for (const order of orders) {
    const key = order.join();
    if (seen.has(key)) continue;
    seen.add(key);
    const o = occ.clone();
    const res: CardPlacement[] = new Array(n);
    let total = 0;
    for (const i of order) {
      const s = specs[i];
      const p = placeCard(o, s.anchor, s.w, s.h, s.dotR);
      total += Number.isFinite(p.cost) ? p.cost : 1e6;
      o.markRect(p.x - 2, p.y - 2, p.x + s.w + 2, p.y + s.h + 2, 2);
      o.markLine([p.leader[0], p.leader[1]], 2);
      res[i] = p;
      if (best && total >= best.total) break;
    }
    if (!best || total < best.total) best = { total, res, occ: o };
  }
  // Two improvement passes: re-place each card with all the others fixed; keep a move only when it lowers the
  // card's own cost.
  const res = best!.res;
  const mark = (o: Occupancy, i: number) => {
    const p = res[i], s = specs[i];
    o.markRect(p.x - 2, p.y - 2, p.x + s.w + 2, p.y + s.h + 2, 2);
    o.markLine([p.leader[0], p.leader[1]], 2);
  };
  for (let pass = 0; pass < (n > 1 ? 2 : 0); pass++) {
    let changed = false;
    for (let i = 0; i < n; i++) {
      const o = occ.clone();
      for (let j = 0; j < n; j++) if (j !== i) mark(o, j);
      const s = specs[i];
      const p = placeCard(o, s.anchor, s.w, s.h, s.dotR);
      // the current spot's cost in the same context
      const cur = placeCardCost(o, s.anchor, res[i], s.w, s.h, s.dotR);
      if (p.cost < cur - 0.5) { res[i] = p; changed = true; }
    }
    if (!changed) break;
  }
  const o = occ.clone();
  for (let i = 0; i < n; i++) mark(o, i);
  occ.g.set(o.g);
  return res;
}

/** Cost of an existing placement, scored like placeCard. */
function placeCardCost(occ: Occupancy, anchor: Pt, p: CardPlacement, w: number, h: number, dotR: number): number {
  const len = Math.hypot(p.leader[1][0] - anchor[0], p.leader[1][1] - anchor[1]);
  const below = p.y > anchor[1] ? 3 : 0;
  return occ.costRect(p.x - 3, p.y - 3, p.x + w + 3, p.y + h + 3) * 12 + (len - dotR) * LEAD_COST + below + occ.costSegment(p.leader[0], p.leader[1], 2) * LEAD_CROSS;
}
