/**
 * Search page filtering (pure).
 *
 * - Scope: future events only (time.ts `isFuture`: today's events that have not started, after-midnight shows of
 *   tonight, untimed events for their whole listing date, and every later date).
 * - Free text: every term must appear in the event's search text (search.json: venue + event name + performers),
 *   lower-cased with accents folded on both sides. Terms match anywhere ("bow ball" finds Bowery Ballroom).
 * - Venue / performer filters: folded substring of the venue name (or an alias) / of any performer name.
 * - Date: listing date (= the night) between from (default today) and to, inclusive.
 * - Time: start after / before, compared on the night's clock — 00:00–05:59 counts as after 23:59, so "after 22:00"
 *   includes a 00:30 set. Untimed events drop out while a time filter is set.
 * - Saved: starred events only.
 * - Sort: soonest first; untimed events after the timed events of their night (`compareByStart`).
 */
import type { AppEvent, Venue } from '../data/load';
import type { SearchFilters } from '../state/session';
import { compareByStart, isFuture, nyParts, NIGHT_ENDS } from './time';

/** Lower-case, accents folded, punctuation to spaces, whitespace collapsed. */
export function fold(s: string): string {
  return s
    .normalize('NFD')
    .replace(/\p{M}+/gu, '')
    .toLowerCase()
    .replace(/[^\p{L}\p{N}]+/gu, ' ')
    .trim();
}

export function terms(text: string): string[] {
  const f = fold(text);
  return f ? f.split(' ') : [];
}

/** 'HH:MM' on the night's clock: after-midnight times sort after 23:59 ('00:30' -> '24:30'). */
export function nightClock(hhmm: string): string {
  if (hhmm >= NIGHT_ENDS) return hhmm;
  const [h, m] = hhmm.split(':');
  return `${String(Number(h) + 24).padStart(2, '0')}:${m}`;
}

export interface SearchInput {
  events: AppEvent[];
  venueById: Map<string, Venue>;
  /** event id -> folded search text (`buildIndex(search.json)`). Events missing from it fall back to their fields. */
  index: Map<string, string>;
  text: string;
  filters: SearchFilters;
  starred: (eventId: string) => boolean;
  at: Date;
}

function textOf(e: AppEvent, venue: Venue | undefined): string {
  return fold([venue?.name ?? '', e.name ?? '', ...e.performers].join(' '));
}

export function hasActiveFilters(text: string, f: SearchFilters): boolean {
  return !!(text.trim() || f.venue.trim() || f.performer.trim() || f.dateFrom || f.dateTo || f.after || f.before || f.saved);
}

export function filterEvents(inp: SearchInput): AppEvent[] {
  const { filters: f, at } = inp;
  const want = terms(inp.text);
  const venueQ = fold(f.venue);
  const perfQ = fold(f.performer);
  const today = nyParts(at).date;
  const from = f.dateFrom && f.dateFrom > today ? f.dateFrom : today;
  const to = f.dateTo || null;
  const after = f.after ? nightClock(f.after) : null;
  const before = f.before ? nightClock(f.before) : null;

  const out: AppEvent[] = [];
  for (const e of inp.events) {
    if (!isFuture(e, at)) continue;
    if (e.date < from || (to && e.date > to)) continue;
    if (f.saved && !inp.starred(e.id)) continue;
    if (after || before) {
      if (!e.startAt) continue;
      const t = nightClock(e.startAt.slice(11, 16));
      if (after && t < after) continue;
      if (before && t > before) continue;
    }
    const venue = inp.venueById.get(e.v);
    if (venueQ) {
      const names = [venue?.name ?? '', ...(venue?.aliases ?? [])].map(fold);
      if (!names.some((n) => n.includes(venueQ))) continue;
    }
    if (perfQ && !e.performers.some((p) => fold(p).includes(perfQ))) continue;
    if (want.length) {
      const idx = inp.index.get(e.id);
      const hay = idx ?? textOf(e, venue);
      if (!want.every((w) => hay.includes(w))) continue;
    }
    out.push(e);
  }
  return out.sort(compareByStart);
}

/** Pre-fold the search index once (search.json is already normalised, but folding is cheap insurance). */
export function buildIndex(entries: { id: string; t: string }[]): Map<string, string> {
  return new Map(entries.map((x) => [x.id, fold(x.t)]));
}

/** Distinct venue names / performer names among future events, for the filter suggestions. */
export function suggestions(events: AppEvent[], venueById: Map<string, Venue>, at: Date): { venues: string[]; performers: string[] } {
  const v = new Set<string>();
  const p = new Set<string>();
  for (const e of events) {
    if (!isFuture(e, at)) continue;
    const name = venueById.get(e.v)?.name;
    if (name) v.add(name);
    for (const x of e.performers) p.add(x);
  }
  const sort = (s: Set<string>) => [...s].sort((a, b) => a.localeCompare(b));
  return { venues: sort(v), performers: sort(p) };
}
