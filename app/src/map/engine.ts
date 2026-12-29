/**
 * The Dusk map engine: MapLibre (PMTiles basemap), the static custom layer, the three.js tube layer (lazy), the
 * route/stub/dot/line-circle GeoJSON layers and a DOM overlay for the flat cards, leaders and street signs.
 *
 * The page (MapPage.tsx) decides *what* to show (origin, composition items, browse mode, selection); the engine
 * decides *how*: camera solving (tilted, turned by BEARING, origin a third of the way down), fades, tube nudging and the
 * screen-space layout of signs and cards. Loaded with a dynamic import so MapLibre is its own chunk.
 */
import { Map as MapLibreMap, Marker, MercatorCoordinate, addProtocol, setWorkerUrl, type GeoJSONSource, type Map as MLMap, type MapMouseEvent } from 'maplibre-gl';
import 'maplibre-gl/dist/maplibre-gl.css';
import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url';
import { Protocol } from 'pmtiles';
import { duskStyle } from './style';
import { StaticLayer } from './staticLayer';
import { BEARING, screenOffset } from './bearing';
import { badgePx, openingPx, spreadBadges } from './badges';
import { FIRM, Occupancy, placeCards, type Pt } from './layout';
import type { TubesLayer, TubeSpec } from './tubes';
import { meters, offset, type LonLat } from '../logic/geo';
import type { TrainOption } from '../routing/train';
import type { Street } from '../routing/astar';
import type { VenueStreet } from '../routing/venueStreet';
import './map.css';

export const PITCH = 52;
/** Keep in step with tubes.ts TUBE_DEPTH_PX (that module is a lazy chunk). Was 150 until 2026-12-20. */
const TUBE_DEPTH_PX = 48;
const NYC_BOUNDS: [LonLat, LonLat] = [[-74.45, 40.4], [-73.5, 41.05]];

export interface CompItem {
  id: string;
  lon: number;
  lat: number;
  name: string;
  /** up to two acts, already joined */
  acts: string;
  /** '8:00 PM' | 'time not listed' */
  time: string;
  walkMin: number | null;
  route: { coords: LonLat[]; streets: Street[]; stubs?: LonLat[][]; venueStreet?: VenueStreet | null } | null;
  train: TrainOption | null;
  /** A card element made by the page (the tapped venue's detail card), used instead of the small flat card. */
  card?: HTMLElement;
}

export interface DotVenue {
  id: string;
  lon: number;
  lat: number;
}

export interface CameraState {
  center: [number, number];
  zoom: number;
  bearing: number;
  pitch: number;
}

export interface EngineOptions {
  container: HTMLElement;
  dataBase: string; // absolute URL of the data folder (…/data/)
  camera: CameraState | null;
  onTapVenue: (id: string) => void;
  onTapEmpty: () => void;
  onUserMove: () => void;
  /** The page's own card (CompItem.card) has been placed on the map. */
  onCardPlaced?: (id: string) => void;
  onCamera: (c: CameraState) => void;
  /** Elements the cards must not cover (search bar, reset button, open sheet). */
  chrome: () => Element[];
  onFirstPaint?: () => void;
}

export interface Insets {
  top: number;
  right: number;
  bottom: number;
  left: number;
}

const reduced = () => typeof matchMedia !== 'undefined' && matchMedia('(prefers-reduced-motion: reduce)').matches;
const FADE_MS = 320;
/** A tap on empty map waits this long, so the first tap of a double-tap zoom is not taken for "close". */
const EMPTY_TAP_MS = 350;
/** The same for a mouse: computers accept a double click up to half a second apart. */
const EMPTY_CLICK_MS = 500;
/** How near a venue's dot a tap counts as that venue (CSS px), and how near a mouse click acts at once. */
const TAP_R = 22;
const CLICK_R = 12;
/** A user zoom of at least this much lays cards and labels out again for the new scale. */
const RELAYOUT_ZOOM = 0.08;

/** Sizes the label and opening pictures are drawn for, CSS px; on screen they are scaled (badges.ts). */
const BADGE_IMG_PX = 20;
const OPENING_IMG_PX = 34;

let protocolAdded = false;

interface PlacedCard { id: string; el: HTMLElement; w: number; h: number; dx: number; dy: number; dotR: number; at: LonLat }
/**
 * Street label style along the routes (2026-12-11: the green NYC street signs were dropped). Default 'setlist':
 * small spaced capitals after a coral dot, beside the street, like a printed setlist. Test-only alternatives for comparison:
 * `?labels=ticket` (a small outlined ticket stub) and `?labels=liner` (Instrument Serif italic, like liner notes).
 */
const LABEL_STYLE = (() => {
  const v = typeof location !== 'undefined' ? new URLSearchParams(location.search).get('labels') : null;
  return v === 'ticket' || v === 'liner' ? v : 'setlist';
})();

interface PlacedSign { el: HTMLElement; at: LonLat; along: LonLat; w: number; lift: number; flat?: boolean }
/** Text-only labels sit just beside their street (CSS px between the line and the text); the ticket sits on it. */
const LABEL_LIFT = LABEL_STYLE === 'ticket' ? 0 : 3;

export class MapEngine {
  readonly map: MLMap;
  private o: EngineOptions;
  private overlay: HTMLDivElement;
  private svg: SVGSVGElement;
  private staticLayer: StaticLayer;
  private tubes: TubesLayer | null = null;
  private tubesLoading: Promise<void> | null = null;
  private youMarker: Marker;
  private pinMarker: Marker;
  private destMarker: Marker;
  private origin: LonLat | null = null;
  private items: CompItem[] = [];
  private shown = false; // composition target state
  private compAlpha = 0; // animated 0..1 (mask clearing)
  private alphaAnim = 0;
  private cards: PlacedCard[] = [];
  private signs: PlacedSign[] = [];
  private circles: { ref: string; at: LonLat }[] = [];
  private tubeNudges: [number, number][] = [];
  private tubeSpecs: TubeSpec[] = [];
  /** Scale of the composition's first layout: the tubes keep that size on screen at every zoom. */
  private tubeScale: { mPerPx: number; zoom: number } | null = null;
  private layoutQueued: 'idle' | 'soon' | null = null;
  private layoutZoom = 0;
  private lastClick = { t: -Infinity, x: 0, y: 0 };
  private emptyTap: ReturnType<typeof setTimeout> | undefined;
  private solving = false;
  private styleReady: Promise<void>;
  private todayDots: DotVenue[] = [];
  private compIds = new Set<string>();
  private lcImages = new Set<string>();
  /** The line labels (upright discs), kept apart and sized for the zoom on every frame. */
  private badgeBox: HTMLDivElement;
  private badges: { ref: string; at: LonLat; el: HTMLCanvasElement }[] = [];
  private quiet: HTMLElement | null = null;
  /** Number of completed composition layouts and when the first one finished (performance.now()); for tests. */
  layoutSeq = 0;
  firstLayoutAt: number | null = null;

  constructor(o: EngineOptions) {
    this.o = o;
    if (!protocolAdded) {
      setWorkerUrl(maplibreWorkerUrl);
      const protocol = new Protocol();
      addProtocol('pmtiles', protocol.tile);
      protocolAdded = true;
    }
    const cam = o.camera;
    this.map = new MapLibreMap({
      container: o.container,
      style: duskStyle(`${o.dataBase}tiles/nyc.pmtiles`),
      center: cam?.center ?? [-73.985, 40.735],
      zoom: cam?.zoom ?? 13.2,
      pitch: PITCH,
      bearing: BEARING,
      maxPitch: 60,
      minZoom: 10.5,
      maxZoom: 18,
      maxBounds: NYC_BOUNDS,
      dragRotate: false,
      pitchWithRotate: false,
      touchPitch: false,
      attributionControl: false,
      fadeDuration: 0,
      renderWorldCopies: false,
      pixelRatio: Math.min(2, typeof devicePixelRatio === 'number' ? devicePixelRatio : 1),
      canvasContextAttributes: { antialias: true },
    });
    this.map.touchZoomRotate.disableRotation();
    this.map.keyboard.disableRotation();

    this.overlay = document.createElement('div');
    this.overlay.className = 'map-overlay';
    this.svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    this.svg.setAttribute('class', 'map-leaders');
    this.badgeBox = document.createElement('div');
    this.badgeBox.className = 'map-badges';
    this.badgeBox.setAttribute('aria-hidden', 'true');
    this.overlay.append(this.badgeBox, this.svg);
    o.container.appendChild(this.overlay);

    const you = document.createElement('div');
    you.className = 'you-dot';
    you.setAttribute('aria-hidden', 'true');
    this.youMarker = new Marker({ element: you, pitchAlignment: 'viewport', rotationAlignment: 'viewport' });
    const pin = document.createElement('div');
    pin.className = 'search-pin';
    pin.setAttribute('aria-hidden', 'true');
    pin.innerHTML = '<svg width="22" height="30" viewBox="0 0 22 30"><path d="M11 29c0 0 9-10.2 9-17.2A9 9 0 0 0 2 11.8C2 18.8 11 29 11 29z" fill="#EFE6DA" stroke="#1C1824" stroke-width="1.4"/><circle cx="11" cy="11.6" r="3.4" fill="#1C1824"/></svg>';
    this.pinMarker = new Marker({ element: pin, anchor: 'bottom', pitchAlignment: 'viewport', rotationAlignment: 'viewport' });
    const dest = document.createElement('div');
    dest.className = 'dest-ring';
    dest.setAttribute('aria-hidden', 'true');
    this.destMarker = new Marker({ element: dest, pitchAlignment: 'viewport', rotationAlignment: 'viewport' });

    this.staticLayer = new StaticLayer((ctx) => this.paintMask(ctx));

    this.styleReady = new Promise((resolve) => {
      this.map.on('load', () => {
        this.map.addLayer(this.staticLayer, 'stubs');
        resolve();
      });
    });
    this.map.once('render', () => o.onFirstPaint?.());
    this.map.on('render', () => this.positionOverlay());
    this.map.on('movestart', (e) => {
      if (this.solving) return;
      clearTimeout(this.emptyTap);
      if ((e as { originalEvent?: Event }).originalEvent) this.o.onUserMove();
    });
    this.map.on('moveend', (e) => {
      if (this.solving) return;
      this.o.onCamera(this.camera());
      // routes stay on screen while the user moves the map; after a zoom, cards and labels are placed again
      const user = !!(e as { originalEvent?: Event }).originalEvent;
      if (user && this.shown && Math.abs(this.map.getZoom() - this.layoutZoom) > RELAYOUT_ZOOM) this.queueLayout(true);
    });
    for (const t of ['touchstart', 'mousedown'] as const) this.map.on(t, () => clearTimeout(this.emptyTap));
    this.map.on('click', (e) => this.onClick(e));
    // the container changes size with desktop layouts (column/panels) and window resizes: lay the composition out again
    this.map.on('resize', () => { if (this.shown) this.queueLayout(); });
  }

  whenReady(): Promise<void> {
    return this.styleReady;
  }

  camera(): CameraState {
    const c = this.map.getCenter();
    return { center: [c.lng, c.lat], zoom: this.map.getZoom(), bearing: BEARING, pitch: this.map.getPitch() };
  }

  resize(): void {
    this.map.resize();
  }

  // ------------------------------------------------------------------------------------------------------------
  // markers and dots

  setMarkers(you: LonLat | null, pin: LonLat | null, origin: LonLat | null): void {
    this.origin = origin;
    if (you) this.youMarker.setLngLat(you).addTo(this.map);
    else this.youMarker.remove();
    if (pin) this.pinMarker.setLngLat(pin).addTo(this.map);
    else this.pinMarker.remove();
    this.map.triggerRepaint();
  }

  /** A ring around the tapped venue. */
  setDestination(p: LonLat | null): void {
    if (p) this.destMarker.setLngLat(p).addTo(this.map);
    else this.destMarker.remove();
  }

  async setTodayVenues(list: DotVenue[]): Promise<void> {
    this.todayDots = list;
    await this.styleReady;
    this.updateDots();
  }

  private updateDots(): void {
    const src = this.map.getSource('dots') as GeoJSONSource | undefined;
    src?.setData({
      type: 'FeatureCollection',
      features: this.todayDots.map((v) => ({
        type: 'Feature',
        properties: { id: v.id, comp: this.compIds.has(v.id) ? 1 : 0 },
        geometry: { type: 'Point', coordinates: [v.lon, v.lat] },
      })),
    });
  }

  /** Browse mode: every venue with shows today glows through the static. */
  setGlow(on: boolean): void {
    this.styleReady.then(() => {
      const d = reduced() ? 0 : FADE_MS;
      this.map.setPaintProperty('dots-glow', 'circle-opacity-transition', { duration: d });
      this.map.setPaintProperty('dots-glow', 'circle-opacity', on ? 0.42 : 0);
      this.map.setPaintProperty('dots', 'circle-opacity', on ? 0.95 : ['case', ['==', ['get', 'comp'], 1], 1, 0.5]);
      this.map.setPaintProperty('dots', 'circle-radius', on ? 3.4 : ['case', ['==', ['get', 'comp'], 1], 3.6, 2.6]);
    });
  }

  showQuiet(text: string | null): void {
    if (!text) { this.quiet?.remove(); this.quiet = null; return; }
    if (!this.quiet) {
      this.quiet = document.createElement('div');
      this.quiet.className = 'map-quiet mcard';
      this.overlay.appendChild(this.quiet);
    }
    this.quiet.innerHTML = '';
    const [a, b] = text.split('|');
    const t = document.createElement('div');
    t.className = 'mcard-name';
    t.textContent = a;
    this.quiet.appendChild(t);
    if (b) {
      const s = document.createElement('div');
      s.className = 'mcard-meta';
      s.textContent = b;
      this.quiet.appendChild(s);
    }
  }

  // ------------------------------------------------------------------------------------------------------------
  // camera

  /**
   * Solve and move to a camera that shows `points` (venues) and the origin inside the screen minus `insets`, tilted
   * 52°, turned by BEARING. `extra` (route vertices) must fit the same rectangle; `deep` (tube slices, drawn TUBE_DEPTH_PX
   * below the street) must fit the screen with their shafts. The origin starts about a third of the way down; once
   * the zoom is found the whole composition is centred in the free area (so a wide, flat composition sits in the
   * middle of the screen instead of leaving the bottom empty). `minSpan` metres across is the closest zoom.
   */
  frame(origin: LonLat, points: LonLat[], insets: Insets, opts: { animate?: boolean; minSpan?: number; maxZoom?: number; extra?: LonLat[]; deep?: LonLat[][]; deepBottom?: number; spanAt?: LonLat } = {}): void {
    const map = this.map;
    const W = map.getContainer().clientWidth, H = map.getContainer().clientHeight;
    if (W < 10 || H < 10) return;
    const start = { center: map.getCenter(), zoom: map.getZoom(), pitch: map.getPitch(), bearing: BEARING };
    const minSpan = opts.minSpan ?? 450;
    // the closest zoom is set by two points minSpan apart, around the origin unless `spanAt` names another centre (a
    // span padded on one side of the origin pushes the drawn route off centre)
    const sc = opts.spanAt ?? origin;
    const pts = [origin, ...points, ...(opts.extra ?? []), screenOffset(sc, -minSpan / 2, 0), screenOffset(sc, minSpan / 2, 0)];
    // tube points resampled every ~40 m; their ends are line circles at street level
    const deep: LonLat[] = [];
    for (const line of opts.deep ?? []) {
      if (line.length < 2) continue;
      pts.push(line[0], line[line.length - 1]);
      for (let i = 1; i < line.length; i++) {
        const a = line[i - 1], b = line[i];
        const n = Math.max(1, Math.ceil(meters(a, b) / 40));
        for (let k = 0; k < n; k++) deep.push([a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n]);
      }
      deep.push(line[line.length - 1]);
    }
    const rect = { l: insets.left, t: insets.top, r: W - insets.right, b: H - insets.bottom };
    // tubes may reach into the bottom card padding (not under a sheet); `deepBottom` sets that limit exactly
    const deepRect = { l: 10, t: insets.top, r: W - 10, b: H - (opts.deepBottom ?? Math.max(14, insets.bottom - 70)) };
    if (rect.r - rect.l < 40 || rect.b - rect.t < 40) return;
    this.solving = true;
    const sinP = Math.sin((PITCH * Math.PI) / 180);
    const place = (z: number, ty: number, txf: number) => {
      map.jumpTo({ center: origin, zoom: z, pitch: PITCH, bearing: BEARING });
      const tx = rect.l + txf * (rect.r - rect.l), tyPx = ty * H;
      for (let k = 0; k < 2; k++) {
        const s = map.project(origin);
        const c = map.unproject([W / 2 + (s.x - tx), H / 2 + (s.y - tyPx)]);
        map.jumpTo({ center: c });
      }
    };
    // Screen extent of everything at the current camera: surface points, and tube points dropped by the tube depth
    // (depth = TUBE_DEPTH_PX at the origin's scale; a vertical drop shows as depth · sin(pitch) · local scale).
    const extent = () => {
      let l = Infinity, t = Infinity, r = -Infinity, b = -Infinity, ok = true;
      for (const p of pts) {
        const s = map.project(p);
        if (s.x < rect.l || s.x > rect.r || s.y < rect.t || s.y > rect.b) ok = false;
        l = Math.min(l, s.x); r = Math.max(r, s.x); t = Math.min(t, s.y); b = Math.max(b, s.y);
      }
      if (deep.length) {
        const k0 = this.pxPerM(origin);
        for (const p of deep) {
          const s = map.project(p);
          const drop = TUBE_DEPTH_PX * sinP * (this.pxPerM(p) / k0);
          const y = s.y + drop + 12, x0 = s.x - 12, x1 = s.x + 12;
          if (x0 < deepRect.l || x1 > deepRect.r || y > deepRect.b) ok = false;
          l = Math.min(l, x0); r = Math.max(r, x1); b = Math.max(b, y - 12);
        }
      }
      return { ok, l, t, r, b };
    };
    const solveZ = (ty: number, txf: number) => {
      let lo = 10.5, hi = opts.maxZoom ?? 16.6;
      place(lo, ty, txf);
      if (!extent().ok) return lo;
      for (let i = 0; i < 10; i++) {
        const mid = (lo + hi) / 2;
        place(mid, ty, txf);
        if (extent().ok) lo = mid; else hi = mid;
      }
      return lo;
    };
    // The origin starts a little above the middle; it may slide sideways or lower when that lets the shows fill
    // the screen (small preference penalties keep it near the design position).
    let best = { z: -Infinity, score: -Infinity, ty: 0.36, tx: 0.5 };
    for (const ty of [0.36, 0.46, 0.56]) for (const tx of [0.5, 0.36, 0.64, 0.24, 0.76]) {
      const z = solveZ(ty, tx);
      const score = z - 0.6 * Math.abs(tx - 0.5) - 0.3 * Math.abs(ty - 0.4);
      if (score > best.score) best = { z, score, ty, tx };
    }
    // Centre the composition in the free area: shift the origin by half the difference of the margins, re-solve.
    let { z, ty, tx } = best;
    for (let k = 0; k < 4; k++) {
      place(z, ty, tx);
      const e = extent();
      const dy = ((rect.b - e.b) - (e.t - rect.t)) / 2;
      const dx = ((rect.r - e.r) - (e.l - rect.l)) / 2;
      if (Math.abs(dy) < 6 && Math.abs(dx) < 6) break;
      const ty2 = Math.max(0.2, Math.min(0.8, ty + dy / H));
      const tx2 = Math.max(0.05, Math.min(0.95, tx + dx / Math.max(1, rect.r - rect.l)));
      const z2 = solveZ(ty2, tx2);
      // lower on screen is nearer the camera (bigger), so the zoom drops a little for the same on-screen size
      if (z2 < z - 0.4) break;
      z = z2; ty = ty2; tx = tx2;
    }
    place(z, ty, tx);
    const end = { center: map.getCenter(), zoom: map.getZoom() };
    map.jumpTo(start);
    this.solving = false;
    const moved = Math.abs(end.zoom - start.zoom) > 0.01 || meters([end.center.lng, end.center.lat], [start.center.lng, start.center.lat]) > 2;
    if (!moved) return;
    if (opts.animate && !reduced()) map.easeTo({ ...end, pitch: PITCH, bearing: BEARING, duration: 700 });
    else map.jumpTo({ ...end, pitch: PITCH, bearing: BEARING });
  }

  /**
   * Centre a tapped venue's route: everything drawn for it (origin, venue, `extra` route vertices, `deep` tube slices)
   * is centred in the screen minus `insets`, as close as the entire route fits, up to `maxZoom` (Waverly, 2026-12-23).
   */
  focus(origin: LonLat, venue: LonLat, insets: Insets, opts: { maxZoom: number; extra?: LonLat[]; deep?: LonLat[][] }): void {
    const map = this.map;
    const W = map.getContainer().clientWidth, H = map.getContainer().clientHeight;
    const rect = { l: insets.left, t: insets.top, r: W - insets.right, b: H - insets.bottom };
    if (rect.r - rect.l < 40 || rect.b - rect.t < 40) return;
    const start = { center: map.getCenter(), zoom: map.getZoom(), pitch: map.getPitch(), bearing: BEARING };
    const pts = [origin, venue, ...(opts.extra ?? [])];
    const deep = (opts.deep ?? []).flat();
    const drop = TUBE_DEPTH_PX * Math.sin((PITCH * Math.PI) / 180) + 8;
    const shift = (dx: number, dy: number) => map.jumpTo({ center: map.unproject([W / 2 - dx, H / 2 - dy]) });
    this.solving = true;
    map.stop();
    // centre everything at zoom z; true when it fits
    const place = (z: number): boolean => {
      map.jumpTo({ center: [(origin[0] + venue[0]) / 2, (origin[1] + venue[1]) / 2], zoom: z, pitch: PITCH, bearing: BEARING });
      let w = 0, h = 0;
      for (let k = 0; k < 4; k++) {
        let l = Infinity, t = Infinity, r = -Infinity, b = -Infinity;
        const add = (p: LonLat, below: number) => {
          const s = map.project(p);
          l = Math.min(l, s.x); r = Math.max(r, s.x); t = Math.min(t, s.y); b = Math.max(b, s.y + below);
        };
        for (const p of pts) add(p, 0);
        for (const p of deep) add(p, drop);
        w = r - l; h = b - t;
        const dx = (rect.l + rect.r) / 2 - (l + r) / 2, dy = (rect.t + rect.b) / 2 - (t + b) / 2;
        if (Math.abs(dx) < 1 && Math.abs(dy) < 1) break;
        shift(dx, dy);
      }
      return w <= rect.r - rect.l && h <= rect.b - rect.t;
    };
    let lo = map.getMinZoom(), hi = opts.maxZoom;
    if (place(lo)) {
      for (let i = 0; i < 11 && hi - lo > 0.005; i++) {
        const mid = (lo + hi) / 2;
        if (place(mid)) lo = mid; else hi = mid;
      }
      place(lo);
    } else {
      for (let k = 0; k < 3; k++) {
        const s = map.project(venue);
        const dx = Math.max(rect.l, Math.min(rect.r, s.x)) - s.x, dy = Math.max(rect.t, Math.min(rect.b, s.y)) - s.y;
        if (Math.abs(dx) < 1 && Math.abs(dy) < 1) break;
        shift(dx, dy);
      }
    }
    const end = { center: map.getCenter(), zoom: map.getZoom() };
    map.jumpTo(start);
    this.solving = false;
    if (reduced()) map.jumpTo({ ...end, pitch: PITCH, bearing: BEARING });
    else map.easeTo({ ...end, pitch: PITCH, bearing: BEARING, duration: 600 });
  }

  jumpTo(c: CameraState): void {
    this.map.jumpTo({ center: c.center, zoom: c.zoom, pitch: PITCH, bearing: BEARING });
  }

  /** Is the point inside the screen minus insets? */
  inView(p: LonLat, insets: Insets): boolean {
    const s = this.map.project(p);
    const c = this.map.getContainer();
    return s.x >= insets.left && s.x <= c.clientWidth - insets.right && s.y >= insets.top && s.y <= c.clientHeight - insets.bottom;
  }

  // ------------------------------------------------------------------------------------------------------------
  // composition

  /** Show these items (routes, trains, cards, signs). The layout runs once the camera settles, then fades in. */
  async setComposition(items: CompItem[], soon = false): Promise<void> {
    await this.styleReady;
    this.items = items;
    this.compIds = new Set(items.map((i) => i.id));
    this.updateDots();
    this.clearOverlay();
    const routes = items.filter((i) => i.route && i.route.coords.length > 1);
    (this.map.getSource('routes') as GeoJSONSource).setData({
      type: 'FeatureCollection',
      features: routes.map((i) => ({ type: 'Feature', properties: { id: i.id }, geometry: { type: 'LineString', coordinates: i.route!.coords } })),
    });
    (this.map.getSource('stubs') as GeoJSONSource).setData({
      type: 'FeatureCollection',
      features: routes.flatMap((i) => (i.route!.stubs ?? []).filter((s) => s.length > 1).map((s) => ({ type: 'Feature' as const, properties: {}, geometry: { type: 'LineString' as const, coordinates: s } }))),
    });
    this.tubeSpecs = items.flatMap((i) => (i.train?.legs ?? []).filter((l) => l.tube.length > 1).map((l) => ({ ref: l.ref, color: l.muted ?? l.colour ?? '#9F9D9E', coords: l.tube })));
    (this.map.getSource('circles') as GeoJSONSource).setData({ type: 'FeatureCollection', features: [] });
    this.setLayerOpacity(0, 0);
    this.tubes?.fade(0, 0);
    this.tubeScale = null;
    this.compAlpha = 0;
    this.shown = items.length > 0;
    if (this.tubeSpecs.length) void this.loadTubes();
    this.queueLayout(soon);
  }

  private loadTubes(): Promise<void> {
    if (!this.tubesLoading) {
      this.tubesLoading = import('./tubes').then(async (m) => {
        await this.styleReady;
        this.tubes = new m.TubesLayer();
        // Above water, parks, streets and the static (so the line colour stays the same all along: under the water
        // or the denser static it used to turn grey), below the walking routes, stubs and dots.
        this.map.addLayer(this.tubes, 'stubs');
        this.queueLayout();
      });
    }
    return this.tubesLoading;
  }

  /** Preload three.js (after the first map is up) so the first train option draws without a wait. */
  warmTubes(): void {
    void this.loadTubes();
  }

  /** Lay out once the camera is still: when the map is idle (tiles drawn), or with `soon` on the next frame. */
  private queueLayout(soon = false): void {
    if (this.layoutQueued === 'soon' || (this.layoutQueued && !soon)) return;
    const mine = (this.layoutQueued = soon ? 'soon' : 'idle');
    const run = () => {
      if (this.layoutQueued !== mine) return; // a sooner one took over
      this.layoutQueued = null;
      if (this.map.isMoving()) { this.queueLayout(soon); return; }
      this.layout();
    };
    this.map.once(soon ? 'render' : 'idle', run);
    this.map.triggerRepaint();
  }

  private setLayerOpacity(v: number, ms: number): void {
    for (const [id, prop, full] of [
      ['route', 'line-opacity', 1],
      ['route-shadow', 'line-opacity', 0.75],
      ['stubs', 'line-opacity', 1],
      ['line-openings', 'icon-opacity', 1],
    ] as const) {
      this.map.setPaintProperty(id, `${prop}-transition`, { duration: ms, delay: 0 });
      this.map.setPaintProperty(id, prop, v * full);
    }
  }

  private applyVisibility(): void {
    const ms = reduced() ? 0 : FADE_MS;
    const on = this.shown;
    this.setLayerOpacity(on ? 1 : 0, ms);
    this.tubes?.fade(on ? 1 : 0, ms);
    this.overlay.classList.toggle('is-hidden', !on);
    this.overlay.style.transitionDuration = `${ms}ms`;
    // animate the mask clearing
    cancelAnimationFrame(this.alphaAnim);
    const from = this.compAlpha, to = on ? 1 : 0, t0 = performance.now();
    const step = () => {
      const k = ms ? Math.min(1, (performance.now() - t0) / ms) : 1;
      this.compAlpha = from + (to - from) * k;
      this.map.triggerRepaint();
      if (k < 1) this.alphaAnim = requestAnimationFrame(step);
    };
    step();
  }

  // ------------------------------------------------------------------------------------------------------------
  // projection helpers

  private project(p: LonLat): Pt {
    const s = this.map.project(p);
    return [s.x, s.y];
  }

  /** Screen position of a point `depth` metres below the street (camera ray through it, met with the ground). */
  private projectDeep(p: LonLat, depth: number): Pt {
    const M = this.staticLayer.matrix;
    if (!M) return this.project(p);
    const P = MercatorCoordinate.fromLngLat({ lng: p[0], lat: p[1] }, -depth);
    const x = M[0] * P.x + M[4] * P.y + M[8] * P.z + M[12];
    const y = M[1] * P.x + M[5] * P.y + M[9] * P.z + M[13];
    const w = M[3] * P.x + M[7] * P.y + M[11] * P.z + M[15];
    const c = this.map.getContainer();
    return [((x / w + 1) / 2) * c.clientWidth, ((1 - y / w) / 2) * c.clientHeight];
  }

  /** Depth of the tubes in metres at the current zoom (constant on screen). */
  private tubeDepth(): number {
    const s = this.tubeScale;
    return s ? TUBE_DEPTH_PX * s.mPerPx * 2 ** (s.zoom - this.map.getZoom()) : 0;
  }

  private pxPerM(p: LonLat): number {
    const a = this.project(p), b = this.project(screenOffset(p, 10, 0));
    return Math.hypot(b[0] - a[0], b[1] - a[1]) / 10;
  }

  // ------------------------------------------------------------------------------------------------------------
  // the static's mask: routes/stubs clear it (red), the origin thins it (green)

  private paintMask(ctx: CanvasRenderingContext2D): void {
    ctx.globalCompositeOperation = 'lighter';
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    if (this.origin) {
      const c = this.project(this.origin);
      const ex0 = Math.abs(this.project(screenOffset(this.origin, 300, 0))[0] - c[0]);
      const ny0 = Math.abs(this.project(screenOffset(this.origin, 0, 300))[1] - c[1]);
      const ex = Math.max(ex0, 80), ny = ny0 * (ex / Math.max(1, ex0));
      if (ex > 2 && ex < 5000) {
        ctx.save();
        ctx.translate(c[0], c[1]);
        ctx.scale(1, Math.max(0.2, ny / ex));
        const g = ctx.createRadialGradient(0, 0, 0, 0, 0, ex);
        g.addColorStop(0, 'rgb(0,150,0)');
        g.addColorStop(0.55, 'rgb(0,95,0)');
        g.addColorStop(1, 'rgb(0,0,0)');
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(0, 0, ex, 0, Math.PI * 2);
        ctx.fill();
        ctx.restore();
      }
    }
    const a = this.compAlpha;
    if (a <= 0.01) return;
    const passes = (line: LonLat[], widths: number[], alphas: number[], minPx: number[]) => {
      if (line.length < 2) return;
      const scr = line.map((p) => this.project(p));
      const CH = 6;
      for (let s = 0; s < scr.length - 1; s += CH) {
        const end = Math.min(scr.length - 1, s + CH);
        const k = this.pxPerM(line[Math.floor((s + end) / 2)]);
        widths.forEach((w, i) => {
          ctx.strokeStyle = `rgba(255,0,0,${alphas[i] * a})`;
          ctx.lineWidth = Math.max(minPx[i], w * k);
          ctx.beginPath();
          ctx.moveTo(scr[s][0], scr[s][1]);
          for (let j = s + 1; j <= end; j++) ctx.lineTo(scr[j][0], scr[j][1]);
          ctx.stroke();
        });
      }
    };
    for (const it of this.items) {
      if (!it.route) continue;
      passes(it.route.coords, [40, 28, 18, 10], [0.2, 0.28, 0.34, 0.5], [46, 32, 21, 12]);
      for (const s of it.route.stubs ?? []) passes(s, [18, 10], [0.3, 0.45], [14, 8]);
    }
  }

  // ------------------------------------------------------------------------------------------------------------
  // layout: tube nudges, line circles, signs, cards

  /** `keep`: laying the same composition out again (no fade). A page-made card still in use stays attached, so it
   * keeps its focus and scroll. */
  private clearOverlay(keep = false): void {
    for (const c of this.cards) if (!this.items.some((i) => i.card === c.el)) c.el.remove();
    for (const s of this.signs) s.el.remove();
    this.cards = [];
    this.signs = [];
    this.svg.innerHTML = '';
    if (!keep) { this.badges = []; this.badgeBox.textContent = ''; }
    if (keep) return;
    this.overlay.classList.add('is-hidden');
    this.overlay.style.transitionDuration = '0ms';
  }

  private chromeRects(): DOMRect[] {
    const base = this.map.getContainer().getBoundingClientRect();
    return this.o.chrome().map((el) => {
      const r = el.getBoundingClientRect();
      return new DOMRect(r.left - base.left, r.top - base.top, r.width, r.height);
    }).filter((r) => r.width > 0 && r.height > 0);
  }

  private layout(): void {
    if (!this.shown) { this.applyVisibility(); return; }
    const map = this.map;
    const W = map.getContainer().clientWidth, H = map.getContainer().clientHeight;
    const again = this.cards.length > 0;
    const prev = new Map(this.cards.map((c) => [c.id, c]));
    this.clearOverlay(again);
    this.layoutZoom = map.getZoom();
    const occ = new Occupancy(W, H); // what cards must avoid
    const signOcc = new Occupancy(W, H); // what signs must avoid (they sit on their street)
    for (const r of this.chromeRects()) {
      occ.markRect(r.left - 6, r.top - 6, r.right + 6, r.bottom + 6, 2);
      signOcc.markRect(r.left - 4, r.top - 4, r.right + 4, r.bottom + 4, 2);
    }
    // safe margins at the screen edge
    occ.markRect(0, 0, W, 4, 2); occ.markRect(0, H - 4, W, H, 2); occ.markRect(0, 0, 4, H, 2); occ.markRect(W - 4, 0, W, H, 2);

    // routes and stubs
    const routeScr: Pt[][] = [];
    for (const it of this.items) {
      if (!it.route) continue;
      const line = it.route.coords.map((p) => this.project(p));
      routeScr.push(line);
      occ.markLine(line, 6, 2); // walking routes: cards never cover them (spec), treated like chrome
      for (const s of it.route.stubs ?? []) occ.markLine(s.map((p) => this.project(p)), 4);
    }

    // tubes: nudge each (≤ 60 m) so on screen it doesn't cover walking routes, then mark pipes, shafts, circles
    const center = this.origin ?? [map.getCenter().lng, map.getCenter().lat] as LonLat;
    const first = !this.tubeScale || this.tubeNudges.length !== this.tubeSpecs.length;
    if (!this.tubeScale) {
      const o = this.project(center);
      const seen = o[0] >= 0 && o[1] >= 0 && o[0] <= W && o[1] <= H;
      this.tubeScale = { mPerPx: seen ? 1 / Math.max(1e-6, this.pxPerM(center)) : this.metersPerPx(), zoom: map.getZoom() };
    }
    const depth = this.tubeDepth();
    const routeOcc = new Occupancy(W, H, 6);
    for (const l of routeScr) routeOcc.markLine(l, 12);
    // Tubes that share a station (e.g. two rides from the same stop) share their nudge, so they rise through one
    // shaft and one opening.
    // They keep it when the same composition is laid out again, so a zoom doesn't move them.
    if (first) this.tubeNudges = [];
    if (first) this.tubeSpecs.forEach((t, i) => {
      const ends = (x: TubeSpec) => [x.coords[0], x.coords[x.coords.length - 1]];
      const j = this.tubeSpecs.slice(0, i).findIndex((u) => ends(u).some((a) => ends(t).some((b) => meters(a, b) < 40)));
      this.tubeNudges.push(j >= 0 ? this.tubeNudges[j] : this.bestNudge(t, depth, routeOcc));
    });
    this.circles = [];
    const hole = openingPx(map.getZoom(), this.tubeScale.zoom) / 2 + 1;
    const tubeScr: Pt[][] = [];
    this.tubeSpecs.forEach((t, i) => {
      const [dx, dy] = this.tubeNudges[i];
      const pts = t.coords.map((p) => offset(p, dx, dy));
      const deep = pts.map((p) => this.projectDeep(p, depth));
      tubeScr.push(deep);
      occ.markLine(deep, 11, FIRM); // tubes: cards avoid them strongly (Dusk brief)
      signOcc.markLine(deep, 6);
      for (const end of [pts[0], pts[pts.length - 1]]) {
        const top = this.project(end), bottom = this.projectDeep(end, depth);
        occ.markLine([top, bottom], 9, FIRM);
        occ.markCircle(top[0], top[1], hole, FIRM); // the opening
        signOcc.markLine([top, bottom], 9);
        signOcc.markCircle(top[0], top[1], hole);
        if (!this.circles.some((c) => c.ref === t.ref && meters(c.at, end) < 40)) this.circles.push({ ref: t.ref, at: end });
      }
    });
    if (this.tubes) this.tubes.setTubes({ center, ...this.tubeScale }, this.tubeSpecs, this.tubeNudges);
    void this.setCircles();
    this.setBadges();
    const disc = badgePx(map.getZoom(), this.tubeScale.zoom) / 2 + 2;
    for (const p of this.badgeSpots()) if (p) { occ.markCircle(p[0], p[1], disc, FIRM); signOcc.markCircle(p[0], p[1], disc, FIRM); }

    // dots (every venue with shows today in view), you, pin
    for (const v of this.todayDots) {
      const s = this.project([v.lon, v.lat]);
      if (s[0] < -20 || s[1] < -20 || s[0] > W + 20 || s[1] > H + 20) continue;
      const comp = this.compIds.has(v.id);
      occ.markCircle(s[0], s[1], comp ? 10 : 6, comp ? 2 : 1); // composition dots: never covered
      signOcc.markCircle(s[0], s[1], comp ? 10 : 6, comp ? 2 : 1);
    }
    if (this.origin) {
      const s = this.project(this.origin);
      occ.markCircle(s[0], s[1], 14, 2); // the you-dot: never covered
      signOcc.markCircle(s[0], s[1], 12, 2);
    }

    // signs: first the street each venue is on, with its building number (always drawn); then each destination's two
    // longest named stretches, a street shared by several routes signed once
    const signed = new Set<string>();
    let tapped: { vs: VenueStreet; sign: PlacedSign; clear: Occupancy } | null = null;
    for (const it of this.items) {
      const vs = it.route?.venueStreet;
      if (!vs) continue;
      // these stand beside their street, so they also keep clear of the walking routes, tubes and the venue's ring
      const clear = signOcc.clone();
      for (const l of routeScr) clear.markLine(l, 2, FIRM);
      for (const l of tubeScr) clear.markLine(l, 5, FIRM);
      for (const x of this.items) { const p = this.project([x.lon, x.lat]); clear.markCircle(p[0], p[1], 14, 2); }
      if (this.youMarker.getElement().isConnected) { const y = this.youMarker.getLngLat(), p = this.project([y.lng, y.lat]); clear.markCircle(p[0], p[1], 12, 2); }
      const sign = this.placeVenueSign(vs, [it.lon, it.lat], clear, signOcc, occ);
      if (it.card) tapped = { vs, sign, clear };
      if (vs.sign) signed.add(vs.sign);
    }
    for (const it of this.items) {
      const streets = (it.route?.streets ?? []).filter((s) => s.sign && s.meters >= 45 && s.coords.length > 1);
      const top = [...streets].sort((a, b) => b.meters - a.meters).slice(0, 2);
      for (const st of top) {
        if (signed.has(st.sign!)) continue;
        const placed = this.placeSign(st, signOcc, occ);
        if (placed) signed.add(st.sign!);
      }
    }

    // cards (several placement orders tried; the cheapest set wins). A venue off screen keeps its card where it was
    // relative to the dot (above it at first), so it is there when the user moves back.
    const dotR = (it: CompItem) => (it.card ? 14 : 9);
    const els = this.items.map((it) => {
      const el = it.card ?? this.cardEl(it);
      if (el.parentNode !== this.overlay) this.overlay.appendChild(el);
      return el;
    });
    const anchors = this.items.map((it) => this.project([it.lon, it.lat]));
    const onScreen = anchors.map((a) => a[0] >= 0 && a[1] >= 0 && a[0] <= W && a[1] <= H);
    const near = this.items.map((_, i) => i).filter((i) => onScreen[i]);
    const placed = placeCards(occ, near.map((i) => ({ anchor: anchors[i], w: els[i].offsetWidth, h: els[i].offsetHeight, dotR: dotR(this.items[i]) })));
    this.items.forEach((it, i) => {
      const w = els[i].offsetWidth, h = els[i].offsetHeight, k = near.indexOf(i), old = prev.get(it.id);
      const d: Pt = k >= 0 ? [placed[k].x - anchors[i][0], placed[k].y - anchors[i][1]] : old ? [old.dx, old.dy] : [-w / 2, -h - dotR(it) - 12];
      this.cards.push({ id: it.id, el: els[i], w, h, dx: d[0], dy: d[1], dotR: dotR(it), at: [it.lon, it.lat] });
    });
    // the detail card is large and may have had to cover its venue's label: the label then moves out from under it
    const t = tapped as { vs: VenueStreet; sign: PlacedSign; clear: Occupancy } | null;
    const c = this.cards.find((x) => x.el === this.items.find((i) => i.card)?.card);
    if (t && c) {
      const a = this.project(c.at), g = t.sign, q = this.project(g.at);
      const ang = g.flat ? 0 : this.screenAngle(g.at, g.along);
      const m: Pt = [q[0] + Math.sin(ang) * g.lift, q[1] - Math.cos(ang) * g.lift];
      const under = [-0.5, -0.25, 0, 0.25, 0.5].some((f) => {
        const x = m[0] + Math.cos(ang) * g.w * f, y = m[1] + Math.sin(ang) * g.w * f;
        return x > a[0] + c.dx - 4 && x < a[0] + c.dx + c.w + 4 && y > a[1] + c.dy - 4 && y < a[1] + c.dy + c.h + 4;
      });
      if (under) {
        g.el.remove();
        this.signs.splice(this.signs.indexOf(g), 1);
        t.clear.markRect(a[0] + c.dx - 4, a[1] + c.dy - 4, a[0] + c.dx + c.w + 4, a[1] + c.dy + c.h + 4, 2);
        this.placeVenueSign(t.vs, [c.at[0], c.at[1]], t.clear, signOcc, occ);
      }
    }
    for (let i = 0; i < this.cards.length; i++) {
      const l = document.createElementNS('http://www.w3.org/2000/svg', 'line');
      this.svg.appendChild(l);
    }
    this.positionOverlay();
    this.applyVisibility();
    this.layoutSeq++;
    if (this.firstLayoutAt == null) this.firstLayoutAt = performance.now();
    for (const it of this.items) if (it.card) this.o.onCardPlaced?.(it.id);
  }

  /** The page's card changed size (e.g. "attended?" appeared): it grows away from its dot, the map stays put. */
  cardResized(el: HTMLElement): void {
    const c = this.cards.find((x) => x.el === el);
    if (!c) return;
    const h = el.offsetHeight;
    if (!h || h === c.h) return;
    if (c.dy + c.h / 2 < 0) c.dy -= h - c.h;
    c.h = h;
    this.positionOverlay();
  }

  private bestNudge(t: TubeSpec, depth: number, routeOcc: Occupancy): [number, number] {
    if (!routeOcc.g.some((v) => v)) return [0, 0];
    const cands: [number, number][] = [[0, 0]];
    for (const d of [20, 40, 60]) for (let k = 0; k < 8; k++) {
      const a = (k / 8) * Math.PI * 2;
      cands.push([Math.round(Math.cos(a) * d), Math.round(Math.sin(a) * d)]);
    }
    let best: [number, number] = [0, 0], bc = Infinity;
    const sample: LonLat[] = [];
    // resample the tube every ~15 m
    for (let i = 1; i < t.coords.length; i++) {
      const a = t.coords[i - 1], b = t.coords[i];
      const n = Math.max(1, Math.ceil(meters(a, b) / 15));
      for (let k = 0; k < n; k++) sample.push([a[0] + ((b[0] - a[0]) * k) / n, a[1] + ((b[1] - a[1]) * k) / n]);
    }
    sample.push(t.coords[t.coords.length - 1]);
    for (const [dx, dy] of cands) {
      let c = Math.hypot(dx, dy) * 0.02;
      for (const p of sample) {
        const s = this.projectDeep(offset(p, dx, dy), depth);
        const cx = Math.floor(s[0] / routeOcc.cell), cy = Math.floor(s[1] / routeOcc.cell);
        if (cx >= 0 && cy >= 0 && cx < routeOcc.cols && cy < routeOcc.rows && routeOcc.g[cy * routeOcc.cols + cx]) c += 1;
      }
      for (const end of [t.coords[0], t.coords[t.coords.length - 1]]) {
        const e = offset(end, dx, dy);
        const top = this.project(e), bot = this.projectDeep(e, depth);
        for (let k = 0; k <= 6; k++) {
          const x = top[0] + ((bot[0] - top[0]) * k) / 6, y = top[1] + ((bot[1] - top[1]) * k) / 6;
          const cx = Math.floor(x / routeOcc.cell), cy = Math.floor(y / routeOcc.cell);
          if (cx >= 0 && cy >= 0 && cx < routeOcc.cols && cy < routeOcc.rows && routeOcc.g[cy * routeOcc.cols + cx]) c += 1;
        }
      }
      if (c < bc - 0.01) { bc = c; best = [dx, dy]; }
    }
    return best;
  }

  private setCircles(): void {
    for (const c of this.circles) if (!this.lcImages.has(c.ref)) this.addOpeningImage(c.ref);
    // the openings shrink with the labels
    const first = this.tubeScale!.zoom;
    const stops = [10, 11, 12, 13, 14, 15, 16, 17, 18].flatMap((z) => [z, openingPx(z, first) / OPENING_IMG_PX]);
    this.map.setLayoutProperty('line-openings', 'icon-size', ['interpolate', ['linear'], ['zoom'], ...stops]);
    (this.map.getSource('circles') as GeoJSONSource).setData({
      type: 'FeatureCollection',
      features: this.circles.map((c) => ({ type: 'Feature', properties: { ref: c.ref }, geometry: { type: 'Point', coordinates: c.at } })),
    });
  }

  private lineColour(ref: string): string {
    return this.tubeSpecs.find((t) => t.ref === ref)?.color ?? '#9F9D9E';
  }

  /** One label per line and station; labels already on screen are kept when the same routes are laid out again. */
  private setBadges(): void {
    const key = (b: { ref: string; at: LonLat }) => `${b.ref}|${b.at.join()}`;
    const old = new Map(this.badges.map((b) => [key(b), b]));
    this.badges = this.circles.map((c) => old.get(key(c)) ?? { ...c, el: this.badgeEl(c.ref) });
    this.badgeBox.replaceChildren(...this.badges.map((b) => b.el));
  }

  /** Where each label goes now (null = the same line's label is already there). */
  private badgeSpots(): (Pt | null)[] {
    if (!this.badges.length || !this.tubeScale) return [];
    const d = badgePx(this.map.getZoom(), this.tubeScale.zoom);
    // a label stands in its opening, so its middle is a little above the station
    const wanted = this.badges.map((b) => { const p = this.project(b.at); return { ref: b.ref, at: [p[0], p[1] - d * 0.2] as Pt }; });
    const keepClear = this.items.map((i) => ({ at: this.project([i.lon, i.lat]), r: 8 }));
    if (this.origin) keepClear.push({ at: this.project(this.origin), r: 9 });
    return spreadBadges(wanted, d, keepClear);
  }

  private positionBadges(): void {
    if (!this.badges.length || !this.tubeScale) return;
    const k = badgePx(this.map.getZoom(), this.tubeScale.zoom) / BADGE_IMG_PX;
    this.badgeSpots().forEach((p, i) => {
      const st = this.badges[i].el.style;
      st.visibility = p ? '' : 'hidden';
      if (p) st.transform = `translate(${p[0].toFixed(1)}px, ${p[1].toFixed(1)}px) translate(-50%, -50%) scale(${k.toFixed(3)})`;
    });
  }

  /** The label itself: a disc in the line colour with its letter (dark on the yellow lines). */
  private badgeEl(ref: string): HTMLCanvasElement {
    const S = BADGE_IMG_PX * 3, cv = document.createElement('canvas');
    cv.width = cv.height = S;
    cv.className = 'map-badge';
    cv.style.width = cv.style.height = `${BADGE_IMG_PX}px`;
    const draw = () => {
      const x = cv.getContext('2d')!, c = S / 2;
      x.clearRect(0, 0, S, S);
      x.beginPath();
      x.arc(c, c, c - 1.5, 0, Math.PI * 2);
      x.fillStyle = this.lineColour(ref);
      x.fill();
      x.lineWidth = 3;
      x.strokeStyle = 'rgba(28,24,36,0.9)';
      x.stroke();
      // a soft top highlight so the disc reads as a glossy token like the tube
      const hl = x.createLinearGradient(0, 0, 0, S);
      hl.addColorStop(0, 'rgba(255,255,255,0.28)');
      hl.addColorStop(0.5, 'rgba(255,255,255,0)');
      x.fillStyle = hl;
      x.beginPath();
      x.arc(c, c, c - 3, 0, Math.PI * 2);
      x.fill();
      x.fillStyle = /^[NQRW]$/.test(ref) ? '#1C1824' : '#FFFFFF';
      x.font = `700 ${Math.round(S * (ref.length > 1 ? 0.42 : 0.66))}px Overpass, Arial, sans-serif`;
      x.textAlign = 'center';
      x.textBaseline = 'middle';
      x.fillText(ref, c, c + S * 0.045);
    };
    draw();
    document.fonts.load('700 20px Overpass').then(draw, () => { /* fallback font */ });
    return cv;
  }

  /** The opening a label stands in (flat on the street, `lo-`), drawn per line: a dark hole with a rim in its colour. */
  private addOpeningImage(ref: string): void {
    this.lcImages.add(ref);
    const O = OPENING_IMG_PX * 2, ov = document.createElement('canvas');
    ov.width = ov.height = O;
    const y = ov.getContext('2d')!;
    const g = y.createRadialGradient(O / 2, O / 2, 2, O / 2, O / 2, O / 2 - 4);
    g.addColorStop(0, 'rgba(8,6,12,0.95)');
    g.addColorStop(0.7, 'rgba(12,10,16,0.9)');
    g.addColorStop(1, 'rgba(12,10,16,0.6)');
    y.fillStyle = g;
    y.beginPath();
    y.arc(O / 2, O / 2, O / 2 - 4, 0, Math.PI * 2);
    y.fill();
    y.lineWidth = 4;
    y.strokeStyle = this.lineColour(ref);
    y.stroke();
    y.lineWidth = 1.5;
    y.strokeStyle = 'rgba(239,230,218,0.55)';
    y.beginPath();
    y.arc(O / 2, O / 2, O / 2 - 1.5, 0, Math.PI * 2);
    y.stroke();
    if (!this.map.hasImage(`lo-${ref}`)) this.map.addImage(`lo-${ref}`, y.getImageData(0, 0, O, O), { pixelRatio: 2 });
  }

  private placeSign(st: Street, signOcc: Occupancy, occ: Occupancy): boolean {
    const el = document.createElement('div');
    el.className = `msign msign-${LABEL_STYLE}`;
    el.textContent = st.sign!;
    this.overlay.appendChild(el);
    const w = el.offsetWidth, h = el.offsetHeight;
    let total = 0;
    const segs: number[] = [];
    for (let i = 1; i < st.coords.length; i++) { const d = meters(st.coords[i - 1], st.coords[i]); segs.push(d); total += d; }
    const at = (f: number): { p: LonLat; q: LonLat } => {
      let m = total * f;
      for (let i = 0; i < segs.length; i++) {
        if (m <= segs[i] || i === segs.length - 1) {
          const a = st.coords[i], b = st.coords[i + 1];
          const k = segs[i] > 0 ? Math.min(1, m / segs[i]) : 0;
          return { p: [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k], q: b };
        }
        m -= segs[i];
      }
      return { p: st.coords[0], q: st.coords[1] };
    };
    let best: { p: LonLat; q: LonLat; ang: number; c: number; s: Pt } | null = null;
    for (const f of [0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74]) {
      const { p, q } = at(f);
      const s = this.project(p);
      const ang = this.screenAngle(p, q);
      const lift = LABEL_LIFT ? h / 2 + LABEL_LIFT : 0;
      const c0: Pt = [s[0] + Math.sin(ang) * lift, s[1] - Math.cos(ang) * lift];
      const c = signOcc.costRotRect(c0[0], c0[1], w + 4, h + 4, ang) + Math.abs(f - 0.5) * 4;
      if (!best || c < best.c) best = { p, q, ang, c, s: c0 };
    }
    if (!best || best.c >= 40) { el.remove(); return false; }
    signOcc.markRotRect(best.s[0], best.s[1], w + 6, h + 6, best.ang);
    occ.markRotRect(best.s[0], best.s[1], w + 6, h + 6, best.ang, 2);
    this.signs.push({ el, at: best.p, along: best.q, w, lift: LABEL_LIFT ? h / 2 + LABEL_LIFT : 0 });
    return true;
  }

  /** The label of a venue's street: along the street, as near the dot as it fits, on either side; never left out. */
  private placeVenueSign(vs: VenueStreet, venue: LonLat, clear: Occupancy, signOcc: Occupancy, occ: Occupancy): PlacedSign {
    const el = document.createElement('div');
    el.className = `msign msign-${LABEL_STYLE} is-venue`;
    el.textContent = vs.label;
    this.overlay.appendChild(el);
    const w = el.offsetWidth, h = el.offsetHeight;
    const v = this.project(venue);
    const others = this.items.map((x) => this.project([x.lon, x.lat])).filter((o) => Math.hypot(o[0] - v[0], o[1] - v[1]) > 1);
    const half = h / 2 + 3;
    const flat = vs.coords.length < 2; // the street is not on the map: level text at the dot
    let best: { p: LonLat; q: LonLat; c: number; s: Pt; ang: number; lift: number } | null = null;
    const consider = (p: LonLat, q: LonLat, lifts: number[]) => {
      const s = this.project(p);
      const ang = flat ? 0 : this.screenAngle(p, q);
      for (const lift of lifts) {
        const c0: Pt = [s[0] + Math.sin(ang) * lift, s[1] - Math.cos(ang) * lift];
        const c = clear.costRotRect(c0[0], c0[1], w + 4, h + 4, ang) + Math.hypot(c0[0] - v[0], c0[1] - v[1]) * 0.5 + (Math.abs(lift) - half) * 1.5
          + (others.some((o) => Math.hypot(c0[0] - o[0], c0[1] - o[1]) < Math.hypot(c0[0] - v[0], c0[1] - v[1])) ? 150 : 0); // not nearer another venue
        if (!best || c < best.c) best = { p, q, c, s: c0, ang, lift };
      }
    };
    if (flat) consider(venue, venue, [half + 16, -(half + 16)]);
    else {
      // every ~10 px of the street within reach of the dot
      const L = vs.coords.map((p) => this.project(p));
      for (let i = 1; i < L.length; i++) {
        const n = Math.max(1, Math.ceil(Math.hypot(L[i][0] - L[i - 1][0], L[i][1] - L[i - 1][1]) / 10));
        if (n > 400) continue;
        for (let k = 0; k < n; k++) {
          const f = k / n, a = vs.coords[i - 1], b = vs.coords[i];
          const x = L[i - 1][0] + (L[i][0] - L[i - 1][0]) * f, y = L[i - 1][1] + (L[i][1] - L[i - 1][1]) * f;
          if (Math.hypot(x - v[0], y - v[1]) > 170) continue;
          consider([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f], b, LABEL_LIFT ? [half, -half, half + 6, -half - 6, half + 12, -half - 12] : [0]);
        }
      }
      // Seen from far away the mapped piece of street is only a few px long, so a label on it would lie across the dot:
      // it may then stand further along the street's line, to either side.
      const A = vs.coords[0], B = vs.coords[vs.coords.length - 1], a = L[0], b = L[L.length - 1];
      const len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (len > 2 && len < w * 1.5) for (let m = -w; m <= len + w; m += 8) {
        if (m >= 0 && m <= len) continue;
        const pt = (t: number): LonLat => [A[0] + ((B[0] - A[0]) * t) / len, A[1] + ((B[1] - A[1]) * t) / len];
        consider(pt(m), pt(m + 8), LABEL_LIFT ? [half, -half, half + 6, -half - 6] : [0]);
      }
      if (!best) consider(vs.coords[0], vs.coords[1], [half]);
    }
    const g = best!;
    signOcc.markRotRect(g.s[0], g.s[1], w + 6, h + 6, g.ang, 2);
    occ.markRotRect(g.s[0], g.s[1], w + 6, h + 6, g.ang, 2);
    const sign: PlacedSign = { el, at: g.p, along: g.q, w, lift: g.lift, flat };
    this.signs.push(sign);
    return sign;
  }

  /** On-screen angle of the street from p towards q, kept readable (−90°..90°). */
  private screenAngle(p: LonLat, q: LonLat): number {
    const a = this.project(p);
    // a point 12 m along the street keeps the angle local
    const d = meters(p, q);
    const f = d > 0 ? Math.min(1, 12 / d) : 0;
    const b = this.project([p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f]);
    let ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
    if (ang > Math.PI / 2) ang -= Math.PI;
    if (ang < -Math.PI / 2) ang += Math.PI;
    // near-vertical streets read bottom to top, as on printed maps
    if (ang > Math.PI * 0.42) ang -= Math.PI;
    return ang;
  }

  private cardEl(it: CompItem): HTMLElement {
    const el = document.createElement('button');
    el.type = 'button';
    el.className = 'mcard';
    el.dataset.id = it.id;
    // no aria-label: the visible text (name, acts, time | walk, train) is the accessible name (WCAG 2.5.3)
    el.addEventListener('click', (e) => { e.stopPropagation(); this.o.onTapVenue(it.id); });
    const name = document.createElement('div');
    name.className = 'mcard-name';
    name.textContent = it.name;
    el.appendChild(name);
    if (it.acts) {
      const acts = document.createElement('div');
      acts.className = 'mcard-acts';
      acts.textContent = it.acts;
      el.appendChild(acts);
    }
    const meta = document.createElement('div');
    meta.className = 'mcard-meta';
    const walk = it.walkMin != null ? `${Math.max(1, Math.round(it.walkMin))} min walk` : '';
    meta.textContent = walk ? `${it.time} | ${walk}` : it.time;
    el.appendChild(meta);
    if (it.train) {
      const t = document.createElement('div');
      t.className = 'mcard-train';
      t.append('or ');
      // one bullet per line ridden; a change of line shows as an arrow, "6→Q" (Waverly 2026-12-27)
      const legs = it.train.legs?.length ? it.train.legs : [it.train];
      legs.forEach((l, k) => {
        const b = document.createElement('span');
        b.className = 'bullet';
        b.style.background = l.muted ?? l.colour ?? '#9F9D9E';
        if (/^[NQRW]$/.test(l.ref)) b.style.color = '#1C1824';
        b.textContent = l.ref;
        if (k) {
          const arrow = document.createElement('span');
          arrow.className = 'mcard-transfer';
          arrow.textContent = '→';
          arrow.setAttribute('aria-label', 'change to');
          t.append(arrow);
        }
        t.append(b);
      });
      t.append(` ${Math.max(1, Math.round(it.train.minutes))} min`);
      el.appendChild(t);
    }
    return el;
  }

  /** Keep cards, leaders and signs attached to the map every frame. */
  private positionOverlay(): void {
    this.positionBadges();
    const lines = this.svg.children;
    this.cards.forEach((c, i) => {
      const a = this.project(c.at);
      c.el.style.transform = `translate(${Math.round(a[0] + c.dx)}px, ${Math.round(a[1] + c.dy)}px)`;
      const l = lines[i] as SVGLineElement | undefined;
      if (l) {
        // leader: from the edge of the dot to the nearest point of the card
        const ex = Math.max(c.dx, Math.min(c.dx + c.w, 0)), ey = Math.max(c.dy, Math.min(c.dy + c.h, 0));
        const L = Math.max(1, Math.hypot(ex, ey)), r = Math.min(1, c.dotR / L);
        l.setAttribute('x1', String(a[0] + ex * r));
        l.setAttribute('y1', String(a[1] + ey * r));
        l.setAttribute('x2', String(a[0] + ex));
        l.setAttribute('y2', String(a[1] + ey));
      }
    });
    for (const s of this.signs) {
      const p = this.project(s.at);
      const ang = s.flat ? 0 : this.screenAngle(s.at, s.along);
      s.el.style.transform = `translate(${p[0].toFixed(1)}px, ${p[1].toFixed(1)}px) rotate(${((ang * 180) / Math.PI).toFixed(2)}deg) translate(-50%, calc(-50% - ${s.lift.toFixed(1)}px))`;
    }
  }

  // ------------------------------------------------------------------------------------------------------------
  // taps

  /**
   * A tap on (or near) a dot opens that venue, on empty map it closes the open one. A double click only zooms in
   * (Waverly, 2026-12-29): its second click is ignored here, and what its first click would do waits until no second
   * one can come, unless that click was right on a venue's dot.
   */
  private onClick(e: MapMouseEvent): void {
    const ev = e.originalEvent as MouseEvent & { pointerType?: string };
    clearTimeout(this.emptyTap);
    const mouse = ev.pointerType ? ev.pointerType === 'mouse' : matchMedia('(hover: hover) and (pointer: fine)').matches;
    const { x, y } = e.point, last = this.lastClick;
    // on touch screens a quick second tap is the zoom gesture too
    const second = mouse ? ev.detail > 1 : ev.timeStamp - last.t < EMPTY_TAP_MS && Math.hypot(x - last.x, y - last.y) < 30;
    this.lastClick = { t: ev.timeStamp, x, y };
    if (second) return;
    const feats = this.map.queryRenderedFeatures([[x - TAP_R, y - TAP_R], [x + TAP_R, y + TAP_R]], { layers: ['dots'] });
    let best: string | null = null, bd = Infinity;
    for (const f of feats) {
      const g = f.geometry as unknown as { coordinates: LonLat };
      const s = this.project(g.coordinates);
      const d = Math.hypot(s[0] - x, s[1] - y);
      if (d < bd) { bd = d; best = String(f.properties?.id); }
    }
    if (best && (!mouse || bd <= CLICK_R)) this.o.onTapVenue(best);
    else this.emptyTap = setTimeout(() => (best ? this.o.onTapVenue(best) : this.o.onTapEmpty()), mouse ? EMPTY_CLICK_MS : EMPTY_TAP_MS);
  }

  /**
   * Test hook (exposed as window.__tunedin only with ?debug=1): what is drawn, in map-container CSS px.
   * Dots are every venue with shows today that is on screen (r = drawn circle radius); routes and stubs are the
   * projected walking lines; tubes are the projected underground pipes, shafts the street-to-pipe segments.
   */
  debugSnapshot() {
    const W = this.map.getContainer().clientWidth, H = this.map.getContainer().clientHeight;
    const depth = this.tubeDepth();
    const pts = (l: LonLat[]) => l.map((p) => this.project(p));
    const tubes = this.tubeSpecs.map((t, i) => {
      const [dx, dy] = this.tubeNudges[i] ?? [0, 0];
      const c = t.coords.map((p) => offset(p, dx, dy));
      return {
        ref: t.ref,
        pipe: c.map((p) => this.projectDeep(p, depth)),
        shafts: [c[0], c[c.length - 1]].map((e) => [this.project(e), this.projectDeep(e, depth)]),
      };
    });
    const base = this.map.getContainer().getBoundingClientRect();
    const rect = (el: Element) => { const r = el.getBoundingClientRect(); return { x: r.left - base.left, y: r.top - base.top, w: r.width, h: r.height }; };
    return {
      W, H,
      shown: this.shown,
      layoutSeq: this.layoutSeq,
      camera: this.camera(),
      origin: this.origin ? this.project(this.origin) : null,
      items: this.items.map((i) => ({ id: i.id, name: i.name, acts: i.acts, time: i.time, walkMin: i.walkMin, train: i.train ? { ref: i.train.ref, refs: (i.train.legs ?? []).map((l) => l.ref), minutes: i.train.minutes } : null, at: this.project([i.lon, i.lat]) })),
      dots: this.todayDots.map((v) => ({ id: v.id, at: this.project([v.lon, v.lat]), r: this.compIds.has(v.id) ? 3.6 : 2.6, comp: this.compIds.has(v.id) }))
        .filter((d) => d.at[0] >= 0 && d.at[1] >= 0 && d.at[0] <= W && d.at[1] <= H),
      routes: this.items.filter((i) => i.route).map((i) => ({ id: i.id, line: pts(i.route!.coords), stubs: (i.route!.stubs ?? []).map(pts) })),
      tubes,
      tubePx: this.tubes?.diameterPx ?? 0,
      badges: this.badges.filter((b) => b.el.style.visibility !== 'hidden').map((b) => ({ ref: b.ref, ...rect(b.el) })),
      cards: this.cards.map((c) => ({ id: c.id, ...rect(c.el) })),
      signs: this.signs.map((s) => ({ text: s.el.textContent, ...rect(s.el), center: this.project(s.at), angle: s.flat ? 0 : this.screenAngle(s.at, s.along), sw: s.el.offsetWidth, sh: s.el.offsetHeight })),
    };
  }

  /** Screen position (map-container CSS px) of a point. */
  projectPoint(p: LonLat): Pt {
    return this.project(p);
  }

  /** For tests/debug: metres per CSS px at the screen centre. */
  metersPerPx(): number {
    const c = this.map.getCenter();
    return (40075016.686 * Math.cos((c.lat * Math.PI) / 180)) / (512 * 2 ** this.map.getZoom());
  }

  destroy(): void {
    this.map.remove();
    this.overlay.remove();
  }
}


