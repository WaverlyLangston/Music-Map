/**
 * Shared fixtures and helpers for the Playwright checks.
 *
 * - `test` adds two automatic fixtures: a console guard (any console error / page error / non-GPU warning fails the
 *   test) and a NYC GeoSearch mock (the workspace and CI must not depend on the live geocoder).
 * - Map helpers talk to the `?debug=1` test hook `window.__tunedin` (MapPage.tsx / MapEngine.debugSnapshot()).
 * - Independent re-implementations of the spec's "today" and zoom rules check what the page chose.
 * - Geometry helpers compute card overlaps from the snapshot (DOM rects + projected routes/tubes/dots).
 */
import { test as base, expect, type Page, type BrowserContext, type TestInfo } from '@playwright/test';
import { mkdirSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
export const SHOTS = join(HERE, 'screenshots');

export const ASTOR = { latitude: 40.72977, longitude: -73.99107 };
export const BOSTON = { latitude: 42.3601, longitude: -71.0589 };
export const NIGHTS = ['2026-12-04T20:00', '2026-12-12T19:00', '2026-12-13T00:30', '2026-12-24T21:00', '2026-12-31T23:30'];
export type Loc = 'astor' | 'denied' | 'boston';

// ---------------------------------------------------------------------------------------------------------------
// data (the same static files the app reads)

export interface Ev { id: string; v: string; performers: string[]; date: string; startAt: string | null; show: { name: string | null; time: string; price: string; label: string } }
export interface Venue { id: string; name: string; address: string; lat: number; lon: number }
const appData = join(HERE, '..', 'public', 'data', 'app');
const APP = JSON.parse(readFileSync(join(appData, 'app.json'), 'utf8'));
export const EVENTS: Ev[] = APP.events;
export const VENUES: Venue[] = APP.venues;
export const VENUE = new Map(VENUES.map((v) => [v.id, v]));

const addDays = (d: string, n: number) => {
  const [y, m, dd] = d.split('-').map(Number);
  return new Date(Date.UTC(y, m - 1, dd + n)).toISOString().slice(0, 10);
};

/** Spec "Today", written independently of the app: not-yet-started events of today's date + before 06:00 tomorrow;
 * untimed events count for their whole listing date. `now` is New York wall time 'YYYY-MM-DDTHH:MM'. */
export function todayIds(now: string): Set<string> {
  const day = now.slice(0, 10);
  const out = new Set<string>();
  for (const e of EVENTS) {
    if (!VENUE.has(e.v)) continue;
    if (!e.startAt) { if (e.date === day) out.add(e.id); continue; }
    if (e.startAt <= now) continue; // started
    const d = e.startAt.slice(0, 10);
    if (d === day || (d === addDays(day, 1) && e.startAt.slice(11, 16) < '06:00')) out.add(e.id);
  }
  return out;
}

/** Spec zoom rule on the page's own walking distances: nearest 3 venues within 2.4 km, widening past it to reach 3. */
export function expectedZoomIds(all: [string, number | null][]): string[] {
  const sorted = [...all].sort((a, b) => (a[1] ?? 1e9) - (b[1] ?? 1e9));
  let chosen = sorted.filter((c) => c[1] != null && c[1] <= 2400).slice(0, 3);
  if (chosen.length < 3) chosen = sorted.slice(0, 3);
  return chosen.map((c) => c[0]);
}

export function metersBetween(a: [number, number], b: [number, number]): number {
  const R = 6371008.8, r = Math.PI / 180;
  const dLat = (b[1] - a[1]) * r, dLon = (b[0] - a[0]) * r;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a[1] * r) * Math.cos(b[1] * r) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

// ---------------------------------------------------------------------------------------------------------------
// fixtures

const IGNORED = /GL Driver Message|GPU stall|SwiftShader|swiftshader|WebGL|Automatic fallback to software|GroupMarkerNotSet|ReadPixels|Service Worker registration blocked by Playwright/i;

/** Mock NYC GeoSearch: a few known texts, everything else "no match". */
const GEO: [RegExp, { label: string; lon: number; lat: number }][] = [
  [/williamsburg|bedford/i, { label: 'Bedford Avenue & North 7 Street, Brooklyn, NY', lon: -73.95717, lat: 40.71789 }],
  [/union sq/i, { label: 'Union Square, Manhattan, NY', lon: -73.99036, lat: 40.73590 }],
  [/harlem|125/i, { label: 'West 125 Street & Lenox Avenue, Manhattan, NY', lon: -73.94512, lat: 40.80794 }],
  [/boston/i, { label: 'Boston, MA', lon: -71.0589, lat: 42.3601 }],
];

export async function mockGeoSearch(ctx: BrowserContext): Promise<void> {
  await ctx.route('https://geosearch.planninglabs.nyc/**', (route) => {
    const text = new URL(route.request().url()).searchParams.get('text') ?? '';
    const hit = GEO.find(([re]) => re.test(text));
    const features = hit ? [{ type: 'Feature', geometry: { type: 'Point', coordinates: [hit[1].lon, hit[1].lat] }, properties: { label: `${hit[1].label}, USA` } }] : [];
    return route.fulfill({ status: 200, contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: JSON.stringify({ type: 'FeatureCollection', features }) });
  });
}

export function guardPage(page: Page, problems: string[]): void {
  page.on('console', (m) => {
    if (m.type() !== 'error' && m.type() !== 'warning') return;
    if (IGNORED.test(m.text())) return;
    problems.push(`console.${m.type()}: ${m.text().slice(0, 300)}`);
  });
  page.on('pageerror', (e) => problems.push(`pageerror: ${e.message}`));
}

export const test = base.extend<{ problems: string[]; consoleGuard: void; geoMock: void }>({
  problems: async ({}, use) => use([]),
  geoMock: [async ({ context }, use) => { await mockGeoSearch(context); await use(); }, { auto: true }],
  consoleGuard: [
    async ({ context, problems }, use) => {
      for (const p of context.pages()) guardPage(p, problems);
      context.on('page', (p) => guardPage(p, problems));
      await use();
      expect(problems, 'console errors / warnings (GPU warnings ignored)').toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };

/** Geolocation for a location scenario (call before the first navigation). */
export async function useLocation(ctx: BrowserContext, loc: Loc): Promise<void> {
  if (loc === 'denied') { await ctx.clearPermissions(); return; }
  await ctx.setGeolocation(loc === 'astor' ? ASTOR : BOSTON);
  await ctx.grantPermissions(['geolocation']);
}

/** Options for an extra context (a new "session") like the project's own. */
export function ctxOptions(info: TestInfo): Parameters<import('@playwright/test').Browser['newContext']>[0] {
  const u = info.project.use;
  return { viewport: u.viewport, deviceScaleFactor: u.deviceScaleFactor, isMobile: u.isMobile, hasTouch: u.hasTouch, userAgent: u.userAgent, baseURL: u.baseURL, timezoneId: u.timezoneId, locale: u.locale, serviceWorkers: 'block' };
}

export const url = (now: string, extra = '') => `./?now=${now}&debug=1${extra}`;

// ---------------------------------------------------------------------------------------------------------------
// map hook

export type Pt = [number, number];
export interface Rect { x: number; y: number; w: number; h: number }
export interface Snapshot {
  W: number; H: number; shown: boolean; layoutSeq: number;
  camera: { center: Pt; zoom: number; pitch: number; bearing: number };
  origin: Pt | null;
  items: { id: string; name: string; acts: string; time: string; walkMin: number | null; here: boolean; train: { ref: string; minutes: number } | null; at: Pt }[];
  dots: { id: string; at: Pt; r: number; comp: boolean }[];
  routes: { id: string; line: Pt[]; stubs: Pt[][] }[];
  tubePx: number;
  tubes: { ref: string; pipe: Pt[]; shafts: [Pt, Pt][] }[];
  cards: (Rect & { id: string })[];
  signs: (Rect & { text: string; center: Pt; angle: number; sw: number; sh: number })[];
}
export interface View { kind: string; origin: Pt; ids: string[]; meters: (number | null)[]; all: [string, number | null][]; todayVenues: number; todayEvents: string[] }

export const snapshot = (page: Page): Promise<Snapshot> => page.evaluate(() => (window as any).__tunedin.snapshot());
export const view = (page: Page): Promise<View | null> => page.evaluate(() => (window as any).__tunedin?.view() ?? null);
export const layoutSeq = (page: Page): Promise<number> => page.evaluate(() => (window as any).__tunedin?.snapshot().layoutSeq ?? 0);

/** Wait until the composition (or the quiet-night card) is drawn after layout #`after`, the camera has settled and the
 * fade-in has finished. */
export async function waitComposed(page: Page, after = 0, timeout = 60_000): Promise<void> {
  await page.waitForFunction(
    (after) => {
      const t = (window as any).__tunedin;
      if (!t) return false;
      const v = t.view();
      if (v && v.todayVenues === 0) return !!document.querySelector('.map-quiet');
      const s = t.snapshot();
      return s.layoutSeq > after && s.shown && s.cards.length === s.items.length && s.items.length > 0 && !t.engine.map.isMoving();
    },
    after,
    { timeout, polling: 200 },
  );
  await settle(page);
}

/** Map idle (tiles drawn) + fade transitions done. */
export async function settle(page: Page): Promise<void> {
  await page.evaluate(() => new Promise<void>((r) => {
    const m = (window as any).__tunedin?.engine?.map;
    if (!m || (m.loaded() && !m.isMoving())) return r();
    m.once('idle', () => r());
    setTimeout(r, 8000);
  }));
  await page.waitForTimeout(500);
}

/** Page coordinates of a point given in map-container px. */
export async function toPage(page: Page, p: Pt): Promise<Pt> {
  const box = (await page.locator('#page-map .map-root').boundingBox())!;
  return [box.x + p[0], box.y + p[1]];
}

export async function tapAt(page: Page, p: Pt, touch: boolean): Promise<void> {
  if (touch) await page.touchscreen.tap(p[0], p[1]);
  else await page.mouse.click(p[0], p[1]);
}

// ---------------------------------------------------------------------------------------------------------------
// geometry

const inter = (a: Rect, b: Rect, pad = 0) => a.x < b.x + b.w + pad && b.x < a.x + a.w + pad && a.y < b.y + b.h + pad && b.y < a.y + a.h + pad;
const grow = (r: Rect, d: number): Rect => ({ x: r.x - d, y: r.y - d, w: r.w + 2 * d, h: r.h + 2 * d });
function circleHits(c: Pt, r: number, b: Rect): boolean {
  const dx = Math.max(b.x - c[0], 0, c[0] - (b.x + b.w)), dy = Math.max(b.y - c[1], 0, c[1] - (b.y + b.h));
  return dx * dx + dy * dy < r * r;
}
/** Does segment p–q come within `half` px of rect b (Liang–Barsky on the grown rect)? */
function segHits(p: Pt, q: Pt, half: number, b0: Rect): boolean {
  const b = grow(b0, half);
  let t0 = 0, t1 = 1;
  const dx = q[0] - p[0], dy = q[1] - p[1];
  for (const [pp, qq] of [[-dx, p[0] - b.x], [dx, b.x + b.w - p[0]], [-dy, p[1] - b.y], [dy, b.y + b.h - p[1]]] as const) {
    if (pp === 0) { if (qq < 0) return false; continue; }
    const t = qq / pp;
    if (pp < 0) { if (t > t1) return false; if (t > t0) t0 = t; } else { if (t < t0) return false; if (t < t1) t1 = t; }
  }
  return true;
}
const lineHits = (line: Pt[], half: number, b: Rect) => line.some((p, i) => i > 0 && segHits(line[i - 1], p, half, b));

/** Does a rotated sign (centre, angle, size) reach into rect b? Sampled every 2 px. */
function rotRectHits(g: { center: Pt; angle: number; sw: number; sh: number }, b: Rect): boolean {
  const ca = Math.cos(g.angle), sa = Math.sin(g.angle);
  for (let u = -g.sw / 2 + 1; u <= g.sw / 2 - 1; u += 2) for (let t = -g.sh / 2 + 1; t <= g.sh / 2 - 1; t += 2) {
    const x = g.center[0] + u * ca - t * sa, y = g.center[1] + u * sa + t * ca;
    if (x > b.x && x < b.x + b.w && y > b.y && y < b.y + b.h) return true;
  }
  return false;
}

export interface Overlaps { hard: string[]; soft: string[] }

/**
 * What the cards cover. Hard (spec: "cards never overlap each other, dots, or the route lines"): another card, any
 * venue dot, the you-dot, a walking route. Soft (the brief: streets, tubes, signs): stubs, tube pipes and shafts,
 * street signs, dots of venues outside the composition. A card is shrunk by 1 px (anti-aliasing) before testing.
 */
export function cardOverlaps(s: Snapshot): Overlaps {
  const hard: string[] = [], soft: string[] = [];
  const name = (id: string) => s.items.find((i) => i.id === id)?.name ?? id;
  const cards = s.cards.map((c) => ({ ...grow(c, -1), id: c.id }));
  cards.forEach((a, i) => cards.slice(i + 1).forEach((b) => { if (inter(a, b)) hard.push(`card "${name(a.id)}" overlaps card "${name(b.id)}"`); }));
  for (const c of cards) {
    for (const d of s.dots) if (circleHits(d.at, d.r + 1.5, c)) (d.comp ? hard : soft).push(`card "${name(c.id)}" covers ${d.comp ? `dot "${name(d.id)}"` : `another venue's dot (${d.id})`}`);
    if (s.origin && circleHits(s.origin, 8, c)) hard.push(`card "${name(c.id)}" covers the you-dot`);
    for (const r of s.routes) if (lineHits(r.line, 1.5, c)) hard.push(`card "${name(c.id)}" covers the route to "${name(r.id)}"`);
    for (const r of s.routes) for (const st of r.stubs) if (lineHits(st, 1.1, c)) { soft.push(`card "${name(c.id)}" covers a street stub on the route to "${name(r.id)}"`); break; }
    for (const t of s.tubes) {
      if (lineHits(t.pipe, 6, c)) soft.push(`card "${name(c.id)}" covers the ${t.ref} tube`);
      for (const sh of t.shafts) if (lineHits(sh, 5, c)) soft.push(`card "${name(c.id)}" covers a ${t.ref} shaft`);
    }
    for (const g of s.signs) if (rotRectHits(g, c)) soft.push(`card "${name(c.id)}" covers sign "${g.text}"`);
    if (c.x < 0 || c.y < 0 || c.x + c.w > s.W || c.y + c.h > s.H) hard.push(`card "${name(c.id)}" is cut off by the screen edge`);
  }
  return { hard: [...new Set(hard)], soft: [...new Set(soft)] };
}

/** Visible text smaller than `min` CSS px inside `root` (sr-only text and hidden/inert pages skipped). */
export async function smallText(page: Page, root = 'body', min = 11): Promise<string[]> {
  return page.evaluate(({ root, min }) => {
    const out: string[] = [];
    const el = document.querySelector(root);
    if (!el) return out;
    const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const seen = new Set<Element>();
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const p = n.parentElement;
      if (!p || seen.has(p) || !n.textContent?.trim()) continue;
      seen.add(p);
      if (p.closest('.sr-only,[hidden],[inert]')) continue;
      if (!(p as any).checkVisibility?.({ checkOpacity: true, checkVisibilityCSS: true })) continue;
      const r = p.getBoundingClientRect();
      if (r.width === 0 || r.height === 0 || r.bottom < 0 || r.top > innerHeight) continue;
      const fs = parseFloat(getComputedStyle(p).fontSize);
      if (fs < min) out.push(`${fs}px ${p.className || p.tagName.toLowerCase()}: "${n.textContent.trim().slice(0, 40)}"`);
    }
    return [...new Set(out)];
  }, { root, min });
}

export async function shot(page: Page, info: TestInfo, name: string): Promise<void> {
  const dir = join(SHOTS, info.project.name);
  mkdirSync(dir, { recursive: true });
  const file = join(dir, `${name}.png`);
  await page.screenshot({ path: file });
  await info.attach(name, { path: file, contentType: 'image/png' });
}

/** Elements of the page chrome a card must stay clear of (container px). */
export async function chromeRects(page: Page): Promise<Rect[]> {
  return page.evaluate(() => {
    const base = document.querySelector('#page-map .map-root')!.getBoundingClientRect();
    return ['.map-search-wrap .searchbar', '.map-reset', '.navbar']
      .map((sel) => document.querySelector(sel)?.getBoundingClientRect())
      .filter((r): r is DOMRect => !!r && r.width > 0)
      .map((r) => ({ x: r.left - base.left, y: r.top - base.top, w: r.width, h: r.height }));
  });
}
export const rectsIntersect = inter;
