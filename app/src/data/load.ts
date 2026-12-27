/**
 * Loads the app data files (docs/app/data-contract.md) from `<BASE_URL>data/app/`.
 * URLs are built from import.meta.env.BASE_URL so the same code works on Pages ('/Music-Map/') and in the
 * native wrap ('./').
 */
import { addDays, todayDate } from '../logic/time';

/** Exactly what the app shows for an event (built by scripts/export_app_data.py; rules A1-A9 in docs/rules.md).
 * The app places these strings as they are; a null value means the slot shows nothing. */
export interface EventShow {
  name: string | null; // event name line (null: no line — the venue name already heads the event)
  performers: string | null; // performers line, e.g. 'A, B, C + 2 more'
  card: string | null; // the map card's acts line
  cardTime: string; // the map card's time, e.g. '8:00 PM' | 'time not listed'
  day: string; // 'Sat Dec 12'
  time: string; // '8:00 PM' | '7:00, 8:45 & 10:15 PM' | 'time not listed'
  when: string; // 'Sat Dec 12 · 8:00 PM'
  price: string; // 'Free' | '$15' | '$45–55' | 'price not listed'
  link: { href: string; label: string } | null; // tickets, else the event page
  label: string; // accessible name: '<name or performers> at <venue>'
  search: string; // folded search text (venue + aliases + event name + performers)
}

export interface AppEvent {
  id: string;
  v: string; // venue id
  date: string; // listing date 'YYYY-MM-DD' (the night of the show)
  startAt: string | null; // 'YYYY-MM-DDTHH:MM' local start on the real calendar day (for "tonight" and sorting)
  performers: string[]; // listing order (performer filter, "performers seen")
  pids: (string | null)[]; // same length as performers
  soldOut: boolean;
  show: EventShow;
}

export interface EventsFile {
  generated_at: string;
  tz: string;
  range: { from: string; to: string };
  events: AppEvent[];
}

export interface Venue {
  id: string;
  name: string;
  address: string;
  borough: string;
  lat: number;
  lon: number;
  website: string | null;
  aliases: string[];
}

export interface Performer {
  name: string;
  links: Partial<Record<'website' | 'bandcamp' | 'spotify' | 'youtube' | 'instagram' | 'soundcloud', string>> &
    Record<string, string>;
}
export type PerformersFile = Record<string, Performer>;

export interface SearchEntry {
  id: string; // event id
  t: string; // normalised venue + event name + performers text
}

export interface AppData {
  events: EventsFile;
  venues: Venue[];
  /** Known music venues without a listed event: found by the map search only. */
  quiet: Venue[];
  /** Both kinds. */
  venueById: Map<string, Venue>;
  performers: PerformersFile;
  search: SearchEntry[];
  /** False while far-off days are still loading in the background (search and calendars may grow). */
  complete: boolean;
}

/** URL of a file under the app's data folder, e.g. dataUrl('app/app.json'). */
export function dataUrl(path: string): string {
  return `${import.meta.env.BASE_URL}data/${path}`;
}

/** The one data file (docs/app/data-contract.md). */
export interface AppFile {
  generated_at: string;
  tz: string;
  range: { from: string; to: string };
  venues: Venue[];
  quiet?: Venue[];
  performers: PerformersFile;
  events: AppEvent[];
}

/** core.json: app.json without its events, plus how many events each listing date has (days/<date>.json). */
export interface CoreFile extends Omit<AppFile, 'events'> {
  days: Record<string, number>;
  /** Mondays of the weeks/<date>.json files (each holds that Monday–Sunday's listing dates). */
  weeks?: string[];
}

/** Days fetched before the map is handed its data: the night before today through NEAR_DAYS - 1 days ahead.
 * `?near=N` overrides it (load experiments). The other days follow in the background. */
export const NEAR_DAYS = 3;
/** Start the background days at the latest this long after the near days arrived, even if the map never drew. */
const BACKGROUND_FALLBACK_MS = 2500;

function nearDays(): number {
  const raw = typeof location !== 'undefined' ? new URLSearchParams(location.search).get('near') : null;
  const n = raw == null ? NaN : Number(raw);
  return Number.isFinite(n) && n >= 0 ? n : NEAR_DAYS;
}

function toAppData(f: AppFile, complete: boolean): AppData {
  return {
    events: { generated_at: f.generated_at, tz: f.tz, range: f.range, events: f.events },
    venues: f.venues,
    quiet: f.quiet ?? [],
    venueById: new Map([...(f.quiet ?? []), ...f.venues].map((v) => [v.id, v])),
    performers: f.performers,
    search: f.events.map((e) => ({ id: e.id, t: e.show.search })),
    complete,
  };
}

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(dataUrl(path));
  if (!res.ok) throw new Error(`Could not load ${path} (${res.status})`);
  return res.json() as Promise<T>;
}

/** Fetch files (paths under data/), a few at a time, keeping their order. */
async function getAll(paths: string[], parallel = 6): Promise<AppEvent[][]> {
  const out: AppEvent[][] = new Array(paths.length);
  let i = 0;
  const worker = async () => {
    while (i < paths.length) {
      const k = i++;
      out[k] = await getJson<AppEvent[]>(paths[k]);
    }
  };
  await Promise.all(Array.from({ length: Math.min(parallel, paths.length) }, worker));
  return out;
}

/** The files for the given dates: a whole week's file where every date of that week is wanted, else day files.
 * Soonest first. */
function filesFor(want: string[], core: CoreFile): string[] {
  const wanted = new Set(want);
  const dates = Object.keys(core.days);
  const out: string[] = [];
  const done = new Set<string>();
  for (const monday of core.weeks ?? []) {
    const inWeek = dates.filter((d) => d >= monday && d <= addDays(monday, 6));
    if (inWeek.length && inWeek.every((d) => wanted.has(d))) {
      out.push(`app/weeks/${monday}.json`);
      inWeek.forEach((d) => done.add(d));
    }
  }
  for (const d of want) if (!done.has(d)) out.push(`app/days/${d}.json`);
  const key = (p: string) => p.slice(-15, -5);
  const today = todayDate();
  // future first (nearest first), then the past (most recent first)
  return out.sort((a, b) => {
    const ka = key(a), kb = key(b);
    const fa = ka >= addDays(today, -6), fb = kb >= addDays(today, -6);
    if (fa !== fb) return fa ? -1 : 1;
    return fa ? (ka < kb ? -1 : 1) : ka > kb ? -1 : 1;
  });
}

let release: () => void = () => {};
const released = new Promise<void>((r) => {
  release = r;
});
/** Let the far-off days start loading: called once the map has drawn its first view (so they don't compete with
 * the map's tiles), or straight away by pages that need everything (search). A fallback timer covers the rest. */
export function releaseBackground(): void {
  release();
}

let all: Promise<AppData> | null = null;

/**
 * The app data, in two steps: `onNear` gets core + the nearest days as soon as they arrive; the returned promise
 * resolves with everything (all days). With `?near=all` (or when the split files are missing) it loads app.json
 * in one go, as before. A failed load can be retried by calling again.
 */
export function loadAppData(onNear?: (d: AppData) => void): Promise<AppData> {
  if (!all) {
    const one = () => getJson<AppFile>('app/app.json').then((f) => toAppData(f, true));
    const near = typeof location !== 'undefined' ? new URLSearchParams(location.search).get('near') : null;
    all =
      near === 'all'
        ? one()
        : getJson<CoreFile>('app/core.json').then(
            async (core) => {
              const today = todayDate();
              const lo = addDays(today, -1);
              const hi = addDays(today, nearDays() - 1);
              const dates = Object.keys(core.days).sort();
              const first = dates.filter((d) => d >= lo && d <= hi);
              const rest = [...dates.filter((d) => d > hi), ...dates.filter((d) => d < lo).reverse()];
              const { days: _d, ...meta } = core;
              const head = (await getAll(first.map((d) => `app/days/${d}.json`))).flat();
              if (onNear && rest.length) onNear(toAppData({ ...meta, events: head }, false));
              await Promise.race([released, new Promise((r) => setTimeout(r, BACKGROUND_FALLBACK_MS))]);
              const tail = (await getAll(filesFor(rest, core))).flat();
              const events = [...head, ...tail].sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
              return toAppData({ ...meta, events }, true);
            },
            () => one(),
          );
    all.catch(() => {
      all = null;
    });
  }
  return all;
}
