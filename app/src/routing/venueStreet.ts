// The street a venue is on, for its map label (Waverly, 2026-12-23: always labelled, with the building number):
// the stretch of the address's street nearest the venue, found on the walk graph by name.
import { haversine, type LonLat, type WalkGraph } from './graph';

export interface VenueStreet {
  /** what the label says: '125 E 11 St' */
  label: string;
  /** the street's own sign text ('E 11 St'), null when the street is not on the graph */
  sign: string | null;
  /** the street around the venue; a single point (the venue) when the street is not on the graph */
  coords: LonLat[];
}

const WORDS: Record<string, string> = {
  street: 'st', avenue: 'ave', av: 'ave', boulevard: 'blvd', place: 'pl', road: 'rd', drive: 'dr', lane: 'ln', parkway: 'pkwy',
  square: 'sq', terrace: 'ter', court: 'ct', plaza: 'plz', highway: 'hwy', bridge: 'br', center: 'ctr',
  east: 'e', west: 'w', north: 'n', south: 's', saint: 'st', fort: 'ft', junior: 'jr',
};
const ALIAS: Record<string, string> = {
  'ave of the americas': '6 ave', 'malcolm x blvd': 'lenox ave', 'dr martin luther king jr blvd': 'w 125 st',
};

/** One spelling per street: 'East 11th Street', 'E 11 St' and 'E 11th St' are the same. */
export function streetKey(s: string): string {
  const k = s.toLowerCase().replace(/[.,'’]/g, '').replace(/\b(\d+)(st|nd|rd|th)\b/g, '$1').split(/\s+/).filter(Boolean).map((w) => WORDS[w] ?? w).join(' ');
  return ALIAS[k] ?? k;
}

/** '125 E 11th St, New York, NY 10003' → number '125', street 'E 11th St'. */
export function splitAddress(address: string): { number: string; street: string } | null {
  const m = /^\s*(\d[\d-]*[A-Za-z]?)\s+([^,]+)/.exec(address);
  return m ? { number: m[1], street: m[2].replace(/\s+(#|apt|fl|floor|suite|ste|unit|bsmt)\b.*$/i, '').trim() } : null;
}

/** An address street written like the other labels: 'E 11th St' → 'E 11 St', '3rd Ave' → '3 Av'. */
const asSign = (street: string) => street.replace(/\b(\d+)(st|nd|rd|th)\b/gi, '$1').replace(/\bAve(nue)?\b/g, 'Av');

/** Metres of street kept on each side of the venue. */
const REACH_M = 400;

export function venueStreet(g: WalkGraph, at: LonLat, address: string): VenueStreet | null {
  const a = splitAddress(address);
  if (!a) return null;
  const want = streetKey(a.street);
  const s = g.nearestEdge(at[0], at[1], (e) => { const n = g.name(e).name; return !!n && streetKey(n) === want; }, 200);
  if (!s) return { label: `${a.number} ${asSign(a.street)}`, sign: null, coords: [at] };
  // follow the street both ways from the venue, straight on at every corner
  const walk = (node: number, first: number, start: LonLat[]): LonLat[] => {
    const out = start;
    let m = 0, x = node;
    const used = new Set([first]);
    for (let i = 1; i < out.length; i++) m += haversine(out[i - 1][0], out[i - 1][1], out[i][0], out[i][1]);
    while (m < REACH_M) {
      const p = out[out.length - 1], q = out[Math.max(0, out.length - 2)];
      const kx = Math.cos(p[1] * Math.PI / 180);
      const dir = Math.atan2(p[1] - q[1], (p[0] - q[0]) * kx);
      let best: LonLat[] | null = null, be = -1, bc = 0.5; // within 60°
      for (let k = g.adjStart[x]; k < g.adjStart[x + 1]; k++) {
        const e = g.adjEdge[k];
        if (used.has(e) || g.ename[e] !== g.ename[s.edge]) continue;
        let pts = g.edgePoints(e);
        if (g.eu[e] !== x) pts = pts.slice().reverse();
        const c = pts.length > 1 ? Math.cos(Math.atan2(pts[1][1] - pts[0][1], (pts[1][0] - pts[0][0]) * kx) - dir) : -1;
        if (out.length < 2 || c > bc) { best = pts; be = e; bc = c; }
      }
      if (!best) break;
      used.add(be);
      out.push(...best.slice(1));
      m += g.elen[be];
      x = g.other(be, x);
    }
    return out;
  };
  const fwd = walk(g.ev[s.edge], s.edge, g.slice(s.edge, s.t, g.elen[s.edge]));
  const back = walk(g.eu[s.edge], s.edge, g.slice(s.edge, s.t, 0));
  const sign = g.name(s.edge).sign ?? asSign(a.street);
  return { label: `${a.number} ${sign}`, sign, coords: [...back.reverse(), ...fwd.slice(1)] };
}
