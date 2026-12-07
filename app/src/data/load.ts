/**
 * Loads the app data files (docs/app/data-contract.md) from `<BASE_URL>data/app/`.
 * URLs are built from import.meta.env.BASE_URL so the same code works on Pages ('/Music-Map/') and in the
 * native wrap ('./').
 */

export interface AppEvent {
  id: string;
  v: string; // venue id
  name: string | null; // null when the title is just the performer names
  performers: string[]; // listing order
  pids: (string | null)[]; // same length as performers
  date: string; // listing date 'YYYY-MM-DD'
  start: string | null; // 'HH:MM'
  doors: string | null; // 'HH:MM'
  startAt: string | null; // 'YYYY-MM-DDTHH:MM' local (start, else doors) on the right calendar day
  price: string | null; // 'Free' | '$15' | …
  ticket: string | null;
  info: string | null;
  soldOut: boolean;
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
  venueById: Map<string, Venue>;
  performers: PerformersFile;
  search: SearchEntry[];
}

/** URL of a file under the app's data folder, e.g. dataUrl('app/events.json'). */
export function dataUrl(path: string): string {
  return `${import.meta.env.BASE_URL}data/${path}`;
}

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(dataUrl(path));
  if (!res.ok) throw new Error(`Could not load ${path} (${res.status})`);
  return (await res.json()) as T;
}

export const loadEvents = () => fetchJson<EventsFile>('app/events.json');
export const loadVenues = () => fetchJson<Venue[]>('app/venues.json');
export const loadPerformers = () => fetchJson<PerformersFile>('app/performers.json');
export const loadSearch = () => fetchJson<SearchEntry[]>('app/search.json');

let all: Promise<AppData> | null = null;

/** All four app files, fetched once per page load. A failed load can be retried by calling again. */
export function loadAppData(): Promise<AppData> {
  if (!all) {
    all = Promise.all([loadEvents(), loadVenues(), loadPerformers(), loadSearch()]).then(
      ([events, venues, performers, search]) => ({
        events,
        venues,
        venueById: new Map(venues.map((v) => [v.id, v])),
        performers,
        search,
      }),
    );
    all.catch(() => {
      all = null;
    });
  }
  return all;
}
