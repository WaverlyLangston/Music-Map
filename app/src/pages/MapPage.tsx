/**
 * Map page (spec "Map page"): first load with geolocation or the fallback origin, the zoom rule, the Dusk
 * composition, glowing dots on pan/zoom (routes stay), tap a dot (route + detail card on the map), reset, search (venues + NYC
 * GeoSearch addresses) and "show on map". The map engine (MapLibre, three.js) is loaded lazily; the walk graph
 * loads in the routing worker after the first basemap paint.
 */
import { isAbove } from '../map/bearing';
import { render } from 'preact';
import type { ComponentType } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import { Page } from './Page';
import { SearchBar } from '../components/SearchBar';
import { NightPicker } from '../components/NightPicker';
import { VenueSheet } from '../components/EventSheet';
import { DetailCard, type DetailInfo, type VenueShows } from '../components/DetailCard';
import { detailsInCard } from '../state/details';
import { session, updatePage, setScroll, type Origin } from '../state/session';
import { openLayer, closeLayer, patchTopLayer } from '../state/history';
import { consumeMapFocus, requestMapFocus } from '../state/mapFocus';
import { appData, appDataError, ensureAppData } from '../data/store';
import { dataUrl, releaseBackground, type AppEvent, type Venue } from '../data/load';
import { compareByStart, formatDate, nightOf, nyWallToInstant, todayDate } from '../logic/time';
import { firstView, searchView, spanOf, type ZoomCandidate } from '../logic/zoom';
import { fallbackPoint } from '../logic/fallback';
import { inNYC, meters, type LonLat } from '../logic/geo';
import { addressMatches, streetAddress, venuesAt } from '../logic/address';
import { todayIndex, chosenNight, nightMoment, stepNight, cardActs, cardTime, venueMatches, exactVenue, type TodayIndex } from '../logic/mapdata';
import { createRoutingClient, type RoutingClient } from '../routing/client';
import type { RouteResult } from '../routing/worker';
import type { MapEngine, CompItem, Insets } from '../map/engine';
import { autocomplete, lookup, type Place } from '../map/geosearch';
import { layout, mapAlwaysShown } from '../state/layout';
import './pages.css';
import { Logo } from '../components/Logo';

// ---------------------------------------------------------------------------------------------------------------
// singletons (the map page stays mounted for the whole session)

let router: RoutingClient | null = null;
function getRouter(): RoutingClient {
  if (!router) router = createRoutingClient(new URL(dataUrl(''), location.href).href);
  return router;
}

let engine: MapEngine | null = null;
let engineLoading: Promise<MapEngine> | null = null;

const DEBUG = typeof location !== 'undefined' && new URLSearchParams(location.search).get('debug') === '1';
let firstPaintAt: number | null = null;
/** Last zoom-rule result (debug hook): kind, origin, chosen venue ids with walking metres, today's venue count. */
let lastView: { kind: string; origin: LonLat; ids: string[]; meters: (number | null)[]; all: [string, number | null][]; todayVenues: number; todayEvents: string[] } | null = null;

/** The orb view is being tried out: its button shows only with ?orbs=1 (Waverly, 2026-12-29). */
const ORBS = typeof location !== 'undefined' && new URLSearchParams(location.search).get('orbs') === '1';
type OrbViewType = typeof import('../orbs/OrbView').default;

const DEFAULT_HOME: LonLat = [-73.9903, 40.7359]; // Union Square, if there is nothing at all to go on

function getPosition(timeout: number): Promise<LonLat | null> {
  return new Promise((resolve) => {
    if (typeof navigator === 'undefined' || !navigator.geolocation) return resolve(null);
    const t = setTimeout(() => resolve(null), timeout + 500);
    navigator.geolocation.getCurrentPosition(
      (p) => { clearTimeout(t); resolve([p.coords.longitude, p.coords.latitude]); },
      () => { clearTimeout(t); resolve(null); },
      { enableHighAccuracy: false, timeout, maximumAge: 120000 },
    );
  });
}

/** The shows of the night the map is on (tonight unless another was picked). */
const tonightOr = (d: NonNullable<typeof appData.value>): TodayIndex =>
  todayIndex(d.events.events, d.venueById, nightMoment(session.value.map.date));

const lonlat = (o: Origin | Venue): LonLat => [o.lon, o.lat];

interface Suggestion {
  kind: 'venue' | 'place';
  label: string;
  sub?: string;
  lon: number;
  lat: number;
  venueId?: string;
}

// ---------------------------------------------------------------------------------------------------------------

/** The tapped venue's detail card: one element for the session, drawn by the page and placed on the map by the engine. */
let cardHost: HTMLElement | null = null;
function getCardHost(): HTMLElement {
  if (!cardHost) {
    const el = (cardHost = document.createElement('div'));
    el.className = 'dcard-host';
    if (typeof ResizeObserver !== 'undefined') new ResizeObserver(() => engine?.cardResized(el)).observe(el);
  }
  return cardHost;
}
/** Closest zoom when a tapped venue's route is centred. */
const FOCUS_ZOOM = 16.2;
/** How long to wait for the walking route before showing the card without it. */
const ROUTE_WAIT_MS = 350;

export function MapPage({ visible }: { visible: boolean }) {
  const s = session.value;
  const m = s.map;
  const data = appData.value;
  const sheet = s.layers.map.find((l) => l.kind === 'sheet');
  const rootRef = useRef<HTMLDivElement>(null);
  const composedOnce = useRef(false);
  const tonightChanged = useRef(true);
  const searchRef = useRef<HTMLDivElement>(null);
  const resetRef = useRef<HTMLButtonElement>(null);
  const orbsRef = useRef<HTMLButtonElement>(null);
  // the orb view, over the map; its layer gives it the back gesture
  const orbsOpen = ORBS && s.layers.map.some((l) => l.id === 'orbs');
  const [OrbView, setOrbView] = useState<ComponentType<Parameters<OrbViewType>[0]> | null>(null);
  /** the venue whose route is drawn once the orb view has closed */
  const routeAfterOrbs = useRef<string | null>(null);
  const [ready, setReady] = useState(!!engine);
  // desktop layouts A/B keep the map on screen beside the other pages
  const drawn = visible || mapAlwaysShown(layout.value);
  const [homeReady, setHomeReady] = useState(!!m.home);
  const [suggest, setSuggest] = useState<Suggestion[]>([]);
  const [suggestOpen, setSuggestOpen] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [focusEvent, setFocusEvent] = useState<string | null>(null);
  /** the running composition, and the running tap: a newer one of its kind cancels the older */
  const token = useRef(0);
  const tapToken = useRef(0);
  const baseItems = useRef<CompItem[]>([]);
  const today = useRef<TodayIndex | null>(null);
  const msgTimer = useRef<ReturnType<typeof setTimeout>>();
  const geoAbort = useRef<AbortController | null>(null);
  const geoTimer = useRef<ReturnType<typeof setTimeout>>();
  // a tapped venue's details are on its map card; layouts A/B keep their side panel (src/state/details.ts)
  const cardMode = detailsInCard(layout.value);
  /** the venue whose card still has to take the focus once it is on the map */
  const focusCard = useRef<string | null>(null);

  useEffect(() => ensureAppData(), []);

  // ---- engine: created the first time the map page is visible, never re-created on tab switches
  useEffect(() => {
    if (!drawn || engine || engineLoading || !rootRef.current) return;
    const root = rootRef.current;
    engineLoading = import('../map/engine').then((mod) => {
      engine = new mod.MapEngine({
        container: root,
        dataBase: new URL(dataUrl(''), location.href).href,
        camera: session.value.map.camera,
        onTapVenue: (id) => { updatePage('map', { searchVenue: null }); void selectVenue(id, { fit: true }); },
        onTapEmpty: () => deselect(true),
        onUserMove: onUserMove,
        onCardPlaced: (id) => {
          if (focusCard.current !== id) return;
          focusCard.current = null;
          getCardHost().querySelector<HTMLElement>('.dcard')?.focus({ preventScroll: true });
        },
        onCamera: (c) => updatePage('map', { camera: c }),
        chrome: () => [searchRef.current, resetRef.current, orbsRef.current, root.parentElement?.querySelector('.sheet')].filter(Boolean) as Element[],
        onFirstPaint: () => {
          getRouter(); // start loading the walk graph once the basemap is drawing
          firstPaintAt = performance.now();
        },
      });
      // the far-off days wait until the first view's tiles are in (src/data/load.ts)
      engine.map.once('idle', releaseBackground);
      if (DEBUG) {
        // test hook (?debug=1 only): engine geometry + what the page chose
        (window as unknown as { __tunedin?: unknown }).__tunedin = {
          engine,
          snapshot: () => engine!.debugSnapshot(),
          view: () => lastView,
          firstPaintAt: () => firstPaintAt,
        };
      }
      setReady(true);
      return engine;
    });
  }, [drawn]);

  // ---- today's shows (recomputed when the data arrives)
  useEffect(() => {
    if (!data) return;
    const before = today.current ? today.current.venues.map((v) => v.id).join() + '|' + today.current.count : null;
    today.current = tonightOr(data);
    // far-off days arriving in the background leave tonight as it was: no new composition (see the effect below)
    tonightChanged.current = before !== today.current.venues.map((v) => v.id).join() + '|' + today.current.count;
    if (ready && engine) void engine.setTodayVenues(today.current.venues.map((v) => ({ id: v.id, lon: v.lon, lat: v.lat })));
  }, [data, ready]);

  // ---- home: the user's location in NYC, else this session's fallback point
  useEffect(() => {
    if (!ready || !data || session.value.map.home) return;
    let alive = true;
    (async () => {
      const pos = await getPosition(7000);
      let home: Origin;
      if (pos && inNYC(pos)) home = { lon: pos[0], lat: pos[1], kind: 'user' };
      else {
        const idx = today.current ?? tonightOr(data);
        const p = fallbackPoint(idx.venues) ?? DEFAULT_HOME;
        engine?.setMarkers(p, null, p); // show "you" early; snapped onto a street below
        const snapped = await getRouter().nearest(p).catch(() => null);
        const q = snapped && meters(snapped, p) < 300 ? snapped : p;
        home = { lon: q[0], lat: q[1], kind: 'fallback' };
      }
      if (!alive) return;
      updatePage('map', { home, origin: home, camera: null, mode: 'composition' });
      setHomeReady(true);
    })();
    return () => { alive = false; };
  }, [ready, data]);

  // ---- first composition (or restore after a reload)
  useEffect(() => {
    if (!ready || !data || !homeReady || !engine) return;
    if (composedOnce.current && !tonightChanged.current) return;
    composedOnce.current = true;
    const st = session.value.map;
    if (!st.origin) return;
    if (st.camera) {
      engine.jumpTo(st.camera);
      void compose(st.origin.kind === 'search' ? 'search' : 'first', { keepCamera: true });
      if (st.selectedVenue && session.value.layers.map.some((l) => l.id === `dot:${st.selectedVenue}`)) void selectVenue(st.selectedVenue, { fit: false });
    } else void compose('first');
  }, [ready, data, homeReady]);

  // ---- "show on map" from search / profile
  const focusSeq = m.focusRequest?.seq;
  useEffect(() => {
    if (!m.focusRequest || !ready || !data || !homeReady) return;
    const req = consumeMapFocus();
    if (!req) return;
    const ev = req.eventId ? data.eventById.get(req.eventId) : undefined;
    if (ev && chosenNight(nightOf(ev)) !== chosenNight(m.date)) {
      // a show on another night: the map turns to that night first
      updatePage('map', { date: chosenNight(nightOf(ev)) });
      today.current = tonightOr(data);
      void selectVenue(req.venueId, { fit: true, eventId: req.eventId });
      void compose('first', { keepCamera: true });
    } else void selectVenue(req.venueId, { fit: true, eventId: req.eventId });
  }, [focusSeq, ready, data, homeReady]);

  // ---- the sheet was closed (back gesture, close button, drag): drop the selection too
  useEffect(() => {
    if (!sheet && session.value.map.selectedVenue) deselect(false);
  }, [!!sheet]);

  // ---- nothing selected (closed, reset, another night, a search): no destination ring
  useEffect(() => {
    if (!m.selectedVenue) engine?.setDestination(null);
  }, [m.selectedVenue]);

  // ---- the orb view: loaded when first opened; on closing, the map is as it was (or draws the route asked for)
  useEffect(() => {
    if (!orbsOpen || OrbView) return;
    import('../orbs/OrbView').then((mod) => setOrbView(() => mod.default), () => {
      say("Couldn't load the orb view. Check your connection and try again.");
      closeLayer('map');
    });
  }, [orbsOpen]);
  const orbsWereOpen = useRef(false);
  useEffect(() => {
    const closed = orbsWereOpen.current && !orbsOpen;
    orbsWereOpen.current = orbsOpen;
    if (!closed) return;
    const id = routeAfterOrbs.current;
    routeAfterOrbs.current = null;
    if (id) {
      updatePage('map', { searchVenue: null });
      void selectVenue(id, { fit: true });
    } else orbsRef.current?.focus({ preventScroll: true });
  }, [orbsOpen]);

  // ---- keep the map sized when the page becomes visible again
  useEffect(() => {
    if (drawn) engine?.resize();
  }, [drawn, layout.value]);

  // ------------------------------------------------------------------------------------------------------------

  /** Free area for the composition: below the search bar, clear of the reset button and the open sheet. */
  function insets(withSheet: boolean): Insets {
    const root = rootRef.current;
    const H = root?.clientHeight ?? 700;
    const sb = searchRef.current;
    const rootTop = root?.getBoundingClientRect().top ?? 0;
    const top = Math.max(0, sb ? sb.getBoundingClientRect().bottom - rootTop : 60);
    const lay = layout.value;
    if (withSheet && detailsInCard(lay)) return lay === 'phone' ? { top: top + 14, left: 30, right: 30, bottom: 74 } : { top: top + 24, left: 80, right: 80, bottom: 96 };
    if (lay === 'phone') {
      if (withSheet) return { top: top + 58, left: 50, right: 50, bottom: H * 0.5 + 34 };
      return { top: top + 62, left: 20, right: 20, bottom: 84 };
    }
    // desktop: the sheet is a phone-width panel at the side (provisional and A: left; B: right)
    const SHEET = 400 + 16 + 40;
    const base = { top: top + 70, left: 60, right: 60, bottom: 96 };
    if (!withSheet) return base;
    if (lay === 'b') return { ...base, right: SHEET };
    if (lay === 'a') return { ...base, left: 440 + 40 };
    return { ...base, left: SHEET };
  }

  /** A venue's shows of the night in start order, plus the show asked for from another page. */
  function eventsAt(v: Venue, eventId: string | null): AppEvent[] {
    const list = [...(today.current?.byVenue.get(v.id) ?? [])];
    const fe = eventId ? appData.value?.eventById.get(eventId) : undefined;
    if (fe && fe.v === v.id && !list.includes(fe)) list.push(fe);
    return list.sort(compareByStart);
  }

  function itemFor(v: Venue, r: RouteResult | null, opts: { event?: AppEvent; estimate?: number; card?: HTMLElement } = {}): CompItem {
    const events = today.current?.byVenue.get(v.id) ?? [];
    const e = opts.event ?? events[0];
    return {
      id: v.id,
      lon: v.lon,
      lat: v.lat,
      name: v.name,
      acts: cardActs(e),
      time: cardTime(e),
      address: streetAddress(v.address),
      walkMin: r ? r.minutes : opts.estimate ?? null,
      route: r ? { coords: r.coords, streets: r.streets, stubs: r.stubs } : null,
      // the subway only when it is not slower than walking (Waverly, 2026-12-11; changes of line allowed)
      train: r?.train && !r.train.slower ? r.train : null,
      card: opts.card,
    };
  }

  /** Draw the composition from the current origin. kind 'first' = zoom rule; 'search' = keep the home span. */
  async function compose(kind: 'first' | 'search', opts: { keepCamera?: boolean } = {}) {
    const eng = engine;
    const d = appData.value;
    const st = session.value.map;
    const origin = st.origin;
    if (!eng || !d || !origin) return;
    const my = ++token.current;
    const idx = today.current ?? tonightOr(d);
    today.current = idx;
    const o = lonlat(origin);
    const home = st.home ? lonlat(st.home) : o;
    eng.setMarkers(home, origin.kind === 'search' ? o : null, o);
    // with a tapped venue showing, only what its closing returns to is worked out: no camera moves, nothing drawn
    const tapped = () => !!session.value.map.selectedVenue;
    void eng.setTodayVenues(idx.venues.map((v) => ({ id: v.id, lon: v.lon, lat: v.lat })));
    eng.setGlow(st.mode === 'browse');

    if (!idx.venues.length) {
      const night = chosenNight(st.date);
      baseItems.current = [];
      if (tapped()) return;
      eng.showQuiet(night ? `no shows ${formatDate(night)}|try another night` : 'no shows tonight|try another night');
      if (DEBUG) lastView = { kind, origin: o, ids: [], meters: [], all: [], todayVenues: 0, todayEvents: [] };
      if (!opts.keepCamera) eng.frame(o, [], insets(false), { minSpan: 1400 });
      await eng.setComposition([]);
      return;
    }
    eng.showQuiet(null);

    // Distances: a quick straight-line estimate frames the camera right away; walking distances replace it
    // as soon as the routing worker has the graph.
    const estimate = (v: Venue) => meters(o, [v.lon, v.lat]) * 1.25;
    const choose = (cands: ZoomCandidate[]) => (kind === 'search' && st.homeSpan ? searchView(o, cands, st.homeSpan) : firstView(o, cands));
    const estCands: ZoomCandidate[] = idx.venues.map((v) => ({ id: v.id, lon: v.lon, lat: v.lat, meters: estimate(v) }));
    let view = choose(estCands);
    const framePts = (ids: string[]) => ids.map((id) => d.venueById.get(id)!).map((v) => [v.lon, v.lat] as LonLat);
    if (!opts.keepCamera && !tapped()) eng.frame(o, framePts(view.ids), insets(false));

    const r = getRouter();
    let walk: (number | null)[] | null = null;
    try {
      const res = await r.routeMany(o, idx.venues.map((v) => [v.lon, v.lat] as LonLat), { maxMeters: 6000, geometry: false });
      walk = res.map((x) => x?.meters ?? null);
    } catch { walk = null; }
    if (my !== token.current) return;
    const cands: ZoomCandidate[] = idx.venues.map((v, i) => ({ id: v.id, lon: v.lon, lat: v.lat, meters: walk ? walk[i] : estimate(v) }));
    const v2 = choose(cands);
    if (kind === 'first' && origin.kind !== 'search') updatePage('map', { homeSpan: spanOf(v2.bounds) });
    if (!opts.keepCamera && !tapped() && v2.ids.join() !== view.ids.join()) eng.frame(o, framePts(v2.ids), insets(false), { animate: true });
    view = v2;
    if (DEBUG) lastView = { kind, origin: o, ids: v2.ids, meters: v2.ids.map((id) => cands.find((c) => c.id === id)!.meters), all: cands.map((c) => [c.id, c.meters]), todayVenues: idx.venues.length, todayEvents: [...idx.byVenue.values()].flat().map((e) => e.id) };

    const routes = await Promise.all(view.ids.map((id) => {
      const v = d.venueById.get(id)!;
      return walk ? r.route({ from: o, to: [v.lon, v.lat], stubs: true }).catch(() => null) : Promise.resolve(null);
    }));
    if (my !== token.current) return;
    const items = view.ids.map((id, i) => {
      const v = d.venueById.get(id)!;
      return itemFor(v, routes[i], { estimate: estimate(v) / 80 });
    });
    baseItems.current = items;
    if (tapped()) return; // a tapped venue's route is showing; base returns on deselect
    // Reframe with what will actually be drawn: walking routes and tube slices (with their shafts) on screen too.
    if (!opts.keepCamera) eng.frame(o, items.map((i) => [i.lon, i.lat] as LonLat), insets(false), { animate: true, ...drawnExtent(items) });
    await eng.setComposition(items);
    eng.warmTubes();
  }

  async function selectVenue(id: string, opts: { fit: boolean; eventId?: string | null }) {
    const eng = engine;
    const d = appData.value;
    const st = session.value.map;
    const v = d?.venueById.get(id);
    if (!eng || !d || !v || !st.origin) return;
    const my = ++tapToken.current;
    setFocusEvent(opts.eventId ?? null);
    updatePage('map', { selectedVenue: id });
    openLayer({ kind: 'sheet', id: `dot:${id}` }, 'map');
    const o = lonlat(st.origin);
    const event = opts.eventId ? d.eventById.get(opts.eventId) : undefined;
    const estimate = meters(o, [v.lon, v.lat]) * 1.25 / 80;
    const inCard = detailsInCard();
    const shownEvent = event && today.current?.byVenue.get(id)?.includes(event) ? event : undefined;
    eng.showQuiet(null);
    eng.setGlow(session.value.map.mode === 'browse');

    const show = async (r: RouteResult | null) => {
      const item = itemFor(v, r, { event: shownEvent, estimate, card: inCard ? getCardHost() : undefined });
      if (inCard) {
        drawCard(v, opts.eventId ?? null, { walkMin: item.walkMin, train: item.train });
        eng.setDestination([v.lon, v.lat]);
        if (opts.fit) eng.focus(o, [v.lon, v.lat], focusInsets(o, v), { maxZoom: FOCUS_ZOOM, ...drawnExtent([item]) });
      } else if (opts.fit) eng.frame(o, [[v.lon, v.lat]], insets(true), { animate: true, maxZoom: FOCUS_ZOOM, minSpan: 500, ...drawnExtent([item]) });
      await eng.setComposition([item], inCard);
    };

    if (inCard) focusCard.current = id;
    const route = getRouter().route({ from: o, to: [v.lon, v.lat], stubs: true }).catch(() => null);
    // usually the route is ready at once; while the walking network still loads, the card comes first
    const wait = setTimeout(() => { if (my === tapToken.current) void show(null); }, ROUTE_WAIT_MS);
    const r = await route;
    clearTimeout(wait);
    if (my !== tapToken.current) return;
    await show(r);
  }

  /** Draw the tapped venue's card into its element (before the engine measures and places it). */
  function drawCard(v: Venue, eventId: string | null, info: DetailInfo) {
    render(
      <DetailCard venues={[v, ...sameBuilding(v)].map((x, k) => showsAt(x, k ? null : eventId))} info={info} onNight={(id, night) => keepVenueOn(id, night)} onClose={() => closeLayer('map')} />,
      getCardHost(),
    );
  }

  /** Other venues at the same address (Waverly, 2026-12-23: show both): those with a show that night, or all of them
   * when the address itself was searched. Their dots lie on top of each other, so one tap has to show them all. */
  function sameBuilding(v: Venue): Venue[] {
    const d = appData.value;
    if (!d) return [];
    const all = session.value.map.searchBuilding && session.value.map.searchVenue === v.id;
    return venuesAt(d.venues, v.address, lonlat(v)).filter((x) => x.id !== v.id && (all || today.current?.byVenue.has(x.id)));
  }

  /** What the card says in place of shows. */
  function emptyNote(v: Venue, night: string | null): string {
    if (night) return `No event on ${formatDate(night)}`;
    const had = appData.value?.events.events.some((e) => e.v === v.id && nightOf(e) === todayDate());
    return had ? 'No more events today' : 'No event today';
  }

  function showsAt(v: Venue, eventId: string | null): VenueShows {
    const events = eventsAt(v, eventId);
    const next = events.length ? null : nextShow(v);
    const night = chosenNight(session.value.map.date);
    return { venue: v, events, note: !events.length && !next ? 'No upcoming events listed' : emptyNote(v, night), next };
  }

  /** The venue's next night with a show: after the night shown, else the first one coming up. */
  function nextShow(v: Venue): VenueShows['next'] {
    const shown = chosenNight(session.value.map.date) ?? todayDate();
    const own = (appData.value?.events.events ?? []).filter((e) => e.v === v.id && nightOf(e) > todayDate()).sort((a, b) => (nightOf(a) < nightOf(b) ? -1 : nightOf(a) > nightOf(b) ? 1 : compareByStart(a, b)));
    const e = own.find((x) => nightOf(x) > shown) ?? own[0];
    return e ? { night: nightOf(e), text: `${formatDate(nightOf(e))}${e.startAt ? `, ${e.show.cardTime}` : ''}` } : null;
  }

  /** Free area for a tapped venue's route: room for its card is kept beyond the venue, on the side away from the origin. */
  function focusInsets(o: LonLat, v: Venue): Insets {
    const ins = insets(true);
    const host = getCardHost();
    if (!host.isConnected) document.body.appendChild(host); // measured off the map the first time (see .dcard-host)
    const room = host.offsetHeight + 26;
    if (host.parentNode === document.body) host.remove();
    return isAbove([v.lon, v.lat], o) ? { ...ins, top: ins.top + room } : { ...ins, bottom: ins.bottom + room };
  }

  /** Route vertices and tube slices of composition items, for framing. */
  function drawnExtent(items: CompItem[]): { extra: LonLat[]; deep: LonLat[][] } {
    const extra: LonLat[] = [];
    for (const it of items) {
      const c = it.route?.coords ?? [];
      for (let i = 0; i < c.length; i++) extra.push(c[i]);
      if (c.length) extra.push(c[c.length - 1]);
    }
    return { extra, deep: items.flatMap((i) => (i.train?.legs ?? []).map((l) => l.tube).filter((t) => t.length > 1)) };
  }

  function deselect(closeSheet: boolean) {
    const st = session.value.map;
    if (!st.selectedVenue) return;
    tapToken.current++;
    updatePage('map', { selectedVenue: null, searchVenue: null });
    if (closeSheet && session.value.layers.map.some((l) => l.kind === 'sheet')) closeLayer('map');
    const eng = engine;
    if (!eng) return;
    if (!today.current?.venues.length) { void compose('first'); return; } // back to the "no shows" note
    if (st.mode === 'browse') {
      // the user has moved the map: the first routes come back, the camera stays where it is
      void eng.setComposition(baseItems.current, true);
      eng.setGlow(true);
    } else {
      // back to the composition's own framing (the tapped venue's framing may leave composition venues off screen)
      const o = st.origin;
      if (o && baseItems.current.length) eng.frame(lonlat(o), baseItems.current.map((i) => [i.lon, i.lat] as LonLat), insets(false), { animate: true, ...drawnExtent(baseItems.current) });
      void eng.setComposition(baseItems.current);
    }
  }

  /** The user moved the map: every other venue's dot lights up; highlighted routes and cards stay (2026-12-23). */
  function onUserMove() {
    if (session.value.map.mode !== 'browse') updatePage('map', { mode: 'browse' });
    engine?.setGlow(true);
  }

  /** A new search, night or reset replaces the tapped venue: its card and route go at once. */
  function clearTapped() {
    tapToken.current++;
    if (session.value.layers.map.some((l) => l.kind === 'sheet')) closeLayer('map');
    if (session.value.map.selectedVenue) void engine?.setComposition([]);
  }

  /** Show another night: same origin, new composition. A searched venue stays, with that night's shows. */
  function showNight(date: string | null) {
    const d = appData.value;
    const st = session.value.map;
    if (!d || chosenNight(date) === chosenNight(st.date)) return;
    if (st.searchVenue && st.searchVenue === st.selectedVenue) {
      keepVenueOn(st.searchVenue, date);
      return;
    }
    token.current++;
    clearTapped();
    updatePage('map', { date: chosenNight(date), selectedVenue: null, mode: 'composition', camera: null });
    today.current = tonightOr(d);
    void compose(st.origin?.kind === 'search' ? 'search' : 'first');
  }

  /** Turn the map to another night and stay with a venue: its card shows that night. */
  function keepVenueOn(id: string, date: string | null) {
    const d = appData.value;
    if (!d) return;
    const same = session.value.map.searchVenue === id;
    updatePage('map', { date: chosenNight(date), searchVenue: id, searchBuilding: same && session.value.map.searchBuilding });
    today.current = tonightOr(d);
    void selectVenue(id, { fit: true });
    void compose('first', { keepCamera: true });
  }

  function reset() {
    const st = session.value.map;
    if (!st.home) return;
    token.current++;
    clearTapped();
    updatePage('map', { origin: st.home, searchText: '', selectedVenue: null, searchVenue: null, mode: 'composition', camera: null });
    setSuggestOpen(false);
    setMessage(null);
    void compose('first');
  }

  // ---- search

  function say(text: string) {
    setMessage(text);
    clearTimeout(msgTimer.current);
    msgTimer.current = setTimeout(() => setMessage(null), 4500);
  }

  /** The orb view: tonight's (or the chosen night's) venues around the map's origin. */
  function orbView() {
    if (!orbsOpen || !OrbView || !data || !m.origin) return null;
    const shown = tonightOr(data);
    const date = night ?? todayDate();
    const all = night ? shown : todayIndex(data.events.events, data.venueById, nyWallToInstant(date, '00:00'));
    const touched = m.orbsTouched ?? [];
    const o = lonlat(m.origin);
    return (
      <OrbView
        visible={visible}
        origin={m.origin}
        allVenues={all.venues}
        venues={shown.venues}
        night={date}
        nightLabel={night ? formatDate(night) : 'tonight'}
        touched={touched.filter((k) => k.startsWith(`${date}|`)).map((k) => k.slice(date.length + 1))}
        onTouched={(id) => {
          const list = session.value.map.orbsTouched ?? [];
          const k = `${date}|${id}`;
          if (!list.includes(k)) updatePage('map', { orbsTouched: [...list, k] });
        }}
        showsAt={(v) => showsAt(v, null)}
        routeTo={async (v) => {
          const r = await getRouter().route({ from: o, to: [v.lon, v.lat] });
          return r && { walkMin: r.minutes, train: r.train && !r.train.slower ? r.train : null };
        }}
        onRoute={(id) => { routeAfterOrbs.current = id; closeLayer('map'); }}
        onClose={() => closeLayer('map')}
      />
    );
  }

  function onSearchInput(text: string) {
    updatePage('map', { searchText: text });
    setMessage(null);
    const d = appData.value;
    const venues = d ? [...new Set([...addressMatches(d.venues, text), ...venueMatches(d.venues, text), ...addressMatches(d.quiet, text), ...venueMatches(d.quiet, text)])].slice(0, 5) : [];
    const vs: Suggestion[] = venues.map((v) => ({ kind: 'venue', label: v.name, sub: v.address, lon: v.lon, lat: v.lat, venueId: v.id }));
    setSuggest(vs);
    setSuggestOpen(!!text.trim());
    clearTimeout(geoTimer.current);
    geoAbort.current?.abort();
    if (text.trim().length < 3) return;
    geoTimer.current = setTimeout(async () => {
      const ac = new AbortController();
      geoAbort.current = ac;
      try {
        const places = await autocomplete(text.trim(), ac.signal);
        if (ac.signal.aborted) return;
        const ps: Suggestion[] = places.slice(0, 4).map((p) => ({ kind: 'place', label: p.label, lon: p.lon, lat: p.lat }));
        setSuggest([...vs, ...ps]);
      } catch {
        /* offline or blocked: venue suggestions still work */
      }
    }, 250);
  }

  /**
   * Go to a search result (Waverly, 2026-12-23). A venue, or an address where a venue is: its card and the route to it
   * from the user, as if its dot was tapped (the card says so when it has no event that night). Any other address: the
   * nearest shows from there.
   */
  async function goToSearch(sg: Suggestion) {
    geoAbort.current?.abort();
    clearTimeout(geoTimer.current);
    setSuggestOpen(false);
    setMessage(null);
    (document.activeElement as HTMLElement | null)?.blur?.();
    const venue = sg.venueId ? appData.value?.venueById.get(sg.venueId) : venueAtPlace(sg);
    if (venue) return goToVenue(venue, sg.label, !sg.venueId);
    token.current++;
    clearTapped();
    updatePage('map', {
      origin: { lon: sg.lon, lat: sg.lat, kind: 'search', label: sg.label },
      searchText: sg.label,
      searchVenue: null,
      selectedVenue: null,
      mode: 'composition',
    });
    await compose('search');
  }

  /** The venue at a geocoded address or place name. Of two in one building, the one with the soonest show leads. */
  function venueAtPlace(p: { label: string; lon: number; lat: number }): Venue | null {
    const d = appData.value;
    if (!d) return null;
    const live = venuesAt(d.venues, p.label, [p.lon, p.lat]);
    const at = live.length ? live : venuesAt(d.quiet, p.label, [p.lon, p.lat]);
    if (!at.length) {
      const name = p.label.split(',')[0];
      const named = exactVenue(d.venues, name) ?? exactVenue(d.quiet, name);
      return named && meters([p.lon, p.lat], lonlat(named)) < 400 ? named : null;
    }
    const first = (v: Venue) => today.current?.byVenue.get(v.id)?.[0];
    return at.sort((a, b) => {
      const x = first(a), y = first(b);
      if (x || y) return x && y ? compareByStart(x, y) : x ? -1 : 1;
      return (nextShow(a)?.night ?? '9') < (nextShow(b)?.night ?? '9') ? -1 : 1;
    })[0];
  }

  function goToVenue(v: Venue, label: string, building: boolean) {
    const st = session.value.map;
    updatePage('map', { searchText: label, searchVenue: v.id, searchBuilding: building });
    if (!st.home || !engine) { requestMapFocus(v.id); return; } // still finding the user: shown once that is known
    const moved = st.origin?.kind === 'search';
    if (moved) {
      // back from a searched address: the route starts at the user again
      updatePage('map', { origin: st.home });
      engine.setMarkers(lonlat(st.home), null, lonlat(st.home));
    }
    updatePage('map', { mode: 'composition' });
    void selectVenue(v.id, { fit: true });
    if (moved) void compose('first', { keepCamera: true });
  }

  async function onSearchSubmit(text: string) {
    const q = text.trim();
    if (!q) return;
    const d = appData.value;
    const pick = (v: Venue) => goToSearch({ kind: 'venue', label: v.name, lon: v.lon, lat: v.lat, venueId: v.id });
    const exact = d ? exactVenue(d.venues, q) ?? exactVenue(d.quiet, q) : null;
    if (exact) return pick(exact);
    // the start of a venue's name counts as that venue, unless it is a place of its own ("Williamsburg")
    const top = suggest[0];
    const started = top?.kind === 'venue' && top.label.toLowerCase().startsWith(q.toLowerCase()) ? d?.venueById.get(top.venueId!) : undefined;
    let place: Place | null = null;
    try {
      place = await lookup(q);
    } catch {
      if (started) return pick(started);
      const at = d ? addressMatches([...d.venues, ...d.quiet], q) : [];
      if (at.length === 1) return pick(at[0]);
      setSuggestOpen(false);
      return say("Address search isn't reachable right now — try a venue name.");
    }
    if (started && place?.label.split(',')[0].trim().toLowerCase() !== q.toLowerCase()) return pick(started);
    if (!place) {
      setSuggestOpen(false);
      return say("Couldn't find that in New York City — try a venue or a street address.");
    }
    return goToSearch({ kind: 'place', label: place.label, lon: place.lon, lat: place.lat });
  }

  // ------------------------------------------------------------------------------------------------------------

  const night = chosenNight(m.date);
  const selected = m.selectedVenue && data ? data.venueById.get(m.selectedVenue) ?? null : null;
  const sheetEvents = selected ? eventsAt(selected, focusEvent) : [];

  return (
    <Page id="map" visible={visible} label="Map" class={`map-page${orbsOpen && OrbView ? ' orbs-open' : ''}`}>
      <div ref={rootRef} class="map-root" aria-label={night ? `Map of shows on ${formatDate(night)}` : "Map of tonight's shows"} role="region" />

      <div ref={searchRef} class="map-search-wrap">
        <div class="head-row">
          <Logo />
          <SearchBar
            class="map-search"
            label="Search venues or NYC addresses"
            value={m.searchText}
            onInput={onSearchInput}
            onSubmit={(v) => void onSearchSubmit(v)}
          />
        </div>
        {suggestOpen && suggest.length > 0 && (
          <ul class="map-suggest card" role="listbox" aria-label="Suggestions">
            {suggest.map((sg, i) => (
              <li key={`${sg.kind}:${sg.label}:${i}`} role="option" aria-selected="false">
                <button type="button" class="map-suggest-item" onClick={() => void goToSearch(sg)}>
                  <span class={sg.kind === 'venue' ? 'name map-suggest-venue' : 'map-suggest-place'}>{sg.label}</span>
                  {sg.sub && <span class="faint map-suggest-sub">{sg.sub}</span>}
                </button>
              </li>
            ))}
          </ul>
        )}
        {data && !suggestOpen && (
          <NightPicker
            night={night}
            today={todayDate()}
            last={data.events.range.to}
            onPick={showNight}
            onStep={(n) => showNight(stepNight(m.date, n, data.events.range.to))}
          />
        )}
        {message && (
          <p class="map-message card" role="status">
            {message}
          </p>
        )}
      </div>

      {appDataError.value && (
        <p class="map-message map-error card" role="alert">
          Couldn't load tonight's shows. <button class="btn" onClick={() => ensureAppData()}>Try again</button>
        </p>
      )}

      <p class="map-attrib faint">© OpenStreetMap</p>

      <button ref={resetRef} class="icon-btn card map-reset" aria-label="Reset view" onClick={reset}>
        <svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6">
          <circle cx="12" cy="12" r="3" fill="currentColor" stroke="none" />
          <path d="M12 3v3M12 18v3M3 12h3M18 12h3" stroke-linecap="round" />
          <circle cx="12" cy="12" r="7" />
        </svg>
      </button>

      {ORBS && (
        <button ref={orbsRef} class="icon-btn card map-orbs" aria-label="See the shows as orbs in space" disabled={!data || !m.origin} onClick={() => openLayer({ kind: 'panel', id: 'orbs' }, 'map')}>
          <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">
            <circle cx="11" cy="13" r="4" />
            <circle cx="19" cy="6.5" r="2.1" opacity=".8" />
            <circle cx="4.5" cy="5.5" r="1.4" opacity=".6" />
            <circle cx="19.5" cy="18.5" r="1.3" opacity=".55" />
          </svg>
        </button>
      )}
      {orbView()}

      <VenueSheet
        open={!cardMode && !!sheet && !!selected}
        full={!!sheet?.full}
        onFullChange={(full) => patchTopLayer({ full }, 'map')}
        onClose={() => closeLayer('map')}
        onScroll={(y) => setScroll('sheet:map', y)}
        venue={selected}
        events={sheetEvents}
        emptyNote={selected ? showsAt(selected, focusEvent).note : undefined}
      />
    </Page>
  );
}
