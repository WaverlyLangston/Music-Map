/**
 * Loads the app data files (docs/app/data-contract.md) from `<BASE_URL>data/app/`.
 * URLs are built from import.meta.env.BASE_URL so the same code works on Pages ('/Music-Map/') and in the
 * native wrap ('./').
 */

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

let all: Promise<AppData> | null = null;

/** app.json, fetched once per page load. A failed load can be retried by calling again. */
export function loadAppData(): Promise<AppData> {
  if (!all) {
    all = fetch(dataUrl('app/app.json'))
      .then((res) => {
        if (!res.ok) throw new Error(`Could not load app/app.json (${res.status})`);
        return res.json() as Promise<AppFile>;
      })
      .then((f) => ({
        events: { generated_at: f.generated_at, tz: f.tz, range: f.range, events: f.events },
        venues: f.venues,
        quiet: f.quiet ?? [],
        venueById: new Map([...(f.quiet ?? []), ...f.venues].map((v) => [v.id, v])),
        performers: f.performers,
        search: f.events.map((e) => ({ id: e.id, t: e.show.search })),
      }));
    all.catch(() => {
      all = null;
    });
  }
  return all;
}
