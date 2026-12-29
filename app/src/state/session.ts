/**
 * Per-session page state.
 *
 * Each page keeps its last state for the session: map camera and origin, open sheet, search text, filters,
 * scroll positions and open subpages ("layers"). It lives in sessionStorage, so it survives tab switches and
 * reloads within the browser tab (or app run) and resets when the tab / app is closed — the spec's "new session
 * opens every page at its default".
 *
 * Later milestones read and write it through the typed helpers below; components subscribe through the
 * `session` signal.
 */
import { signal, type Signal } from '@preact/signals';

export type PageId = 'map' | 'search' | 'profile';
export const PAGES: PageId[] = ['profile', 'map', 'search'];
export const DEFAULT_PAGE: PageId = 'map';

/** An overlay on a page that owns a browser-history entry: a bottom sheet, a full-list subpage or a side panel. */
export interface Layer {
  kind: 'sheet' | 'subpage' | 'panel';
  /** e.g. 'dot:v_123', 'event:e_456', 'upcoming', 'history', 'account', 'account/settings' */
  id: string;
  /** Sheet height the user dragged to. */
  full?: boolean;
}

export interface Camera {
  center: [number, number]; // [lon, lat]
  zoom: number;
  bearing: number;
  pitch: number;
}

export interface Origin {
  lon: number;
  lat: number;
  kind: 'user' | 'search' | 'fallback';
  label?: string;
}

export interface MapPageState {
  camera: Camera | null; // null = first-load view
  origin: Origin | null; // current origin (searched point or user/fallback)
  home: Origin | null; // the session's user location or fallback point (reset returns here)
  selectedVenue: string | null; // venue whose route/card/dot sheet is shown
  searchText: string;
  /** "Show on map" from an event sheet elsewhere: the map should focus this venue, then call consumeMapFocus(). */
  focusRequest: MapFocusRequest | null;
  /** 'composition' = the Dusk composition is drawn; 'browse' = the user moved the map (glowing dots only). */
  mode: 'composition' | 'browse';
  /** Span [width, height] in metres of the first-load view (search keeps it). */
  homeSpan: [number, number] | null;
  /** The night shown ('2027-01-09'); null = tonight. */
  date: string | null;
  /** The venue shown by a search (kept, with its card, when the night changes); null once closed or another is tapped. */
  searchVenue: string | null;
  /** The search was for the building's address: every venue in it is on the card, with or without shows. */
  searchBuilding?: boolean;
  /** Orbs touched this session, as '<night>|<venue id>' (the orb view's third colour). */
  orbsTouched?: string[];
}

export interface MapFocusRequest {
  venueId: string;
  eventId: string | null;
  /** Increments on every request, so asking for the same venue twice still registers. */
  seq: number;
}

export interface SearchFilters {
  venue: string;
  performer: string;
  dateFrom: string | null; // null = today onward
  dateTo: string | null;
  after: string | null; // 'HH:MM' start after
  before: string | null; // 'HH:MM' start before
  saved: boolean;
}

export interface SearchPageState {
  text: string;
  filters: SearchFilters;
  /** Which filter editor is open under the chips (null = none). */
  openFilter: 'venue' | 'performer' | 'date' | 'time' | null;
  /** Result rows rendered so far (the list grows as you scroll); kept so scroll restores after a reload. */
  limit: number;
}

export interface ProfilePageState {
  /** Ids of "Did you go?" prompts already shown this session (so they appear once per session at most). */
  promptsShown: string[];
}

export interface SessionState {
  v: 1;
  page: PageId;
  map: MapPageState;
  search: SearchPageState;
  profile: ProfilePageState;
  /** Open overlays per page, bottom first. */
  layers: Record<PageId, Layer[]>;
  /** Scroll offsets by key, e.g. 'search', 'profile', 'profile/upcoming', 'sheet:dot:v_1'. */
  scroll: Record<string, number>;
}

export const STORAGE_KEY = 'tunedin.session.v1';
/** Search results render in steps of this many rows. */
export const SEARCH_PAGE_SIZE = 120;

export function defaultSession(): SessionState {
  return {
    v: 1,
    page: DEFAULT_PAGE,
    map: { camera: null, origin: null, home: null, selectedVenue: null, searchText: '', focusRequest: null, mode: 'composition', homeSpan: null, searchVenue: null, date: null },
    search: {
      text: '',
      filters: { venue: '', performer: '', dateFrom: null, dateTo: null, after: null, before: null, saved: false },
      openFilter: null,
      limit: SEARCH_PAGE_SIZE,
    },
    profile: { promptsShown: [] },
    layers: { map: [], search: [], profile: [] },
    scroll: {},
  };
}

function storage(): Storage | null {
  try {
    return typeof sessionStorage !== 'undefined' ? sessionStorage : null;
  } catch {
    return null; // e.g. storage disabled
  }
}

/** Read the stored session, falling back to defaults for anything missing or malformed. */
export function readSession(store: Storage | null = storage()): SessionState {
  const d = defaultSession();
  try {
    const raw = store?.getItem(STORAGE_KEY);
    if (!raw) return d;
    const s = JSON.parse(raw) as Partial<SessionState>;
    if (s.v !== 1) return d;
    return {
      v: 1,
      page: PAGES.includes(s.page as PageId) ? (s.page as PageId) : d.page,
      map: { ...d.map, ...s.map },
      search: { ...d.search, ...s.search, filters: { ...d.search.filters, ...s.search?.filters } },
      profile: { ...d.profile, ...s.profile },
      layers: { ...d.layers, ...s.layers },
      scroll: { ...s.scroll },
    };
  } catch {
    return d;
  }
}

export function writeSession(s: SessionState, store: Storage | null = storage()): void {
  try {
    store?.setItem(STORAGE_KEY, JSON.stringify(s));
  } catch {
    /* quota or disabled storage: state still works in memory */
  }
}

/** The live session. Replace the value (never mutate it) so subscribers update; persisted on every change. */
export const session: Signal<SessionState> = signal(readSession());

// Persist, debounced (scroll handlers write often); flushed when the page is hidden or unloaded.
let timer: ReturnType<typeof setTimeout> | null = null;
export function flushSession(): void {
  if (timer) clearTimeout(timer);
  timer = null;
  writeSession(session.value);
}
session.subscribe(() => {
  if (timer) clearTimeout(timer);
  timer = setTimeout(flushSession, 120);
});
if (typeof addEventListener !== 'undefined' && typeof document !== 'undefined') {
  addEventListener("pagehide", flushSession);
  document.addEventListener('visibilitychange', () => document.visibilityState === "hidden" && flushSession());
}

// ---------------------------------------------------------------------------------------------------------------
// Typed helpers for the pages

type PageStateMap = { map: MapPageState; search: SearchPageState; profile: ProfilePageState };

export function pageState<P extends PageId>(p: P): PageStateMap[P] {
  return session.value[p] as PageStateMap[P];
}

/** Shallow-merge a patch into one page's state. */
export function updatePage<P extends PageId>(p: P, patch: Partial<PageStateMap[P]>): void {
  const s = session.value;
  session.value = { ...s, [p]: { ...s[p], ...patch } };
}

export function updateSearchFilters(patch: Partial<SearchFilters>): void {
  const s = session.value;
  session.value = { ...s, search: { ...s.search, filters: { ...s.search.filters, ...patch } } };
}

export function getScroll(key: string): number {
  return session.value.scroll[key] ?? 0;
}

export function setScroll(key: string, y: number): void {
  const s = session.value;
  if (s.scroll[key] === y) return;
  session.value = { ...s, scroll: { ...s.scroll, [key]: Math.round(y) } };
}

export function layersOf(p: PageId): Layer[] {
  return session.value.layers[p];
}

export function topLayer(p: PageId): Layer | undefined {
  const l = session.value.layers[p];
  return l[l.length - 1];
}

/** Internal: set a page's layer stack (use the router's openLayer/closeLayer so history stays in step). */
export function setLayers(p: PageId, layers: Layer[]): void {
  const s = session.value;
  session.value = { ...s, layers: { ...s.layers, [p]: layers } };
}

export function setPage(p: PageId): void {
  if (session.value.page !== p) session.value = { ...session.value, page: p };
}

/** Back to defaults (e.g. tests, or a "reset app" setting later). */
export function resetSession(): void {
  session.value = defaultSession();
}
