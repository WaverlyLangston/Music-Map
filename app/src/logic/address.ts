// Comparing street addresses written in different ways (venue data, OpenStreetMap, NYC GeoSearch, what a user types).
import { meters, type LonLat } from './geo';
import type { Venue } from '../data/load';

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

/** The part of an address a small card shows: '125 E 11th St, New York, NY 10003' → '125 E 11th St'. */
export function streetAddress(address: string): string {
  return address.split(',')[0].trim();
}

/** Pins of the same address from two sources are at most this far apart (the same number and street exists in several
 * boroughs, e.g. 345 Grand St in Manhattan and in Brooklyn). */
const SAME_ADDRESS_M = 400;

const num = (n: string) => n.replace(/-/g, '').toLowerCase();

/** The venues at a geocoded address: same building number and street, close by. */
export function venuesAt(venues: Venue[], label: string, at: LonLat): Venue[] {
  const q = splitAddress(label);
  if (!q) return [];
  const key = streetKey(q.street);
  return venues.filter((v) => {
    const a = splitAddress(v.address);
    return !!a && num(a.number) === num(q.number) && streetKey(a.street) === key && meters(at, [v.lon, v.lat]) <= SAME_ADDRESS_M;
  });
}

/** Venues whose address the typed text starts ('125 e 11' → Webster Hall) or contains ('125 East 11th Street New York'). */
export function addressMatches(venues: Venue[], text: string): Venue[] {
  const q = splitAddress(text);
  if (!q) return [];
  const key = streetKey(q.street);
  return venues.filter((v) => {
    const a = splitAddress(v.address);
    if (!a || num(a.number) !== num(q.number)) return false;
    const k = streetKey(a.street);
    return k.startsWith(key) || key.startsWith(`${k} `);
  });
}
