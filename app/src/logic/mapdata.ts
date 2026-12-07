/** Map page data rules (pure): today's shows by venue, card text, venue suggestions for the map search. */
import type { AppEvent, Venue } from '../data/load';
import { compareByStart, formatTime, isToday, now } from './time';
import { fold } from './search';

export interface TodayIndex {
  /** Venues with at least one show today. */
  venues: Venue[];
  /** Today's shows per venue, in start order. */
  byVenue: Map<string, AppEvent[]>;
  count: number;
}

export function todayIndex(events: AppEvent[], venueById: Map<string, Venue>, at: Date = now()): TodayIndex {
  const byVenue = new Map<string, AppEvent[]>();
  let count = 0;
  for (const e of events) {
    if (!isToday(e, at) || !venueById.has(e.v)) continue;
    count++;
    const l = byVenue.get(e.v);
    if (l) l.push(e); else byVenue.set(e.v, [e]);
  }
  for (const l of byVenue.values()) l.sort(compareByStart);
  const venues = [...byVenue.keys()].map((id) => venueById.get(id)!).sort((a, b) => (a.id < b.id ? -1 : 1));
  return { venues, byVenue, count };
}

/** The card's second line: up to two acts (the event name when no performers are listed). */
export function cardActs(e: AppEvent | undefined): string {
  if (!e) return '';
  if (e.performers.length) return e.performers.slice(0, 2).join(', ');
  return e.name ?? '';
}

/** '8:00 PM' or 'time not listed'. */
export function cardTime(e: AppEvent | undefined): string {
  if (!e?.startAt) return 'time not listed';
  return formatTime(e.startAt.slice(11, 16));
}

/** Venues whose name or alias matches the typed text: prefix matches first, then word starts, then anywhere. */
export function venueMatches(venues: Venue[], text: string, max = 5): Venue[] {
  const q = fold(text);
  if (q.length < 2) return [];
  const scored: { v: Venue; s: number }[] = [];
  for (const v of venues) {
    let best = Infinity;
    for (const n of [v.name, ...v.aliases]) {
      const f = fold(n);
      const g = f.replace(/^the /, '');
      const s = f.startsWith(q) || g.startsWith(q) ? 0 : f.includes(` ${q}`) ? 1 : f.includes(q) ? 2 : Infinity;
      best = Math.min(best, s);
    }
    if (best < Infinity) scored.push({ v, s: best });
  }
  scored.sort((a, b) => a.s - b.s || a.v.name.localeCompare(b.v.name));
  return scored.slice(0, max).map((x) => x.v);
}

/** The venue the submitted text names exactly (folded), if any. */
export function exactVenue(venues: Venue[], text: string): Venue | null {
  const q = fold(text).replace(/^the /, '');
  if (!q) return null;
  return venues.find((v) => [v.name, ...v.aliases].some((n) => fold(n).replace(/^the /, '') === q)) ?? null;
}
