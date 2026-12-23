/**
 * A tapped venue (Waverly, 2026-12-23): its card on the map grows to show the details (no bottom sheet), the camera
 * centres and fits the entire route, the venue's own street is labelled with its number, and the highlighted route stays while the user pans and zooms.
 */
import { test, expect, useLocation, url, waitComposed, settle, snapshot, toPage, tapAt, shot, cardOverlaps, chromeRects, rectsIntersect, metersBetween, todayIds, ASTOR, EVENTS, VENUE, type Snapshot } from './helpers';

const NOW = '2026-12-12T19:00';
type P = import('@playwright/test').Page;

test.beforeEach(async ({ context, page }) => {
  await useLocation(context, 'astor');
  await page.goto(url(NOW));
  await waitComposed(page);
});

async function tapVenue(page: P, s: Snapshot, id: string, touch: boolean) {
  await tapAt(page, await toPage(page, s.dots.find((d) => d.id === id)!.at), touch);
  const card = page.locator('#page-map .dcard');
  await page.waitForFunction(([id, seq]) => {
    const t = (window as any).__tunedin;
    const x = t.snapshot();
    return x.layoutSeq > seq && x.items.length === 1 && x.items[0].id === id && x.routes.length === 1 && x.cards.length === 1 && !t.engine.map.isMoving();
  }, [id, s.layoutSeq] as const, { timeout: 30_000 });
  await expect(card.getByRole('heading', { name: VENUE.get(id)!.name })).toBeVisible();
  await settle(page);
  return card;
}

async function drag(page: P, dx: number, dy: number) {
  const box = (await page.locator('#page-map .map-root').boundingBox())!;
  const x = box.x + 24, y = box.y + box.height * 0.8;
  await page.mouse.move(x, y);
  await page.mouse.down();
  for (let i = 1; i <= 10; i++) await page.mouse.move(x + (dx * i) / 10, y + (dy * i) / 10);
  await page.mouse.up();
  await page.waitForTimeout(900);
}

/** Every highlighted route is on screen, clear of the search bar and the bottom bar. */
function wholeRoutes(t: Snapshot, what: string) {
  for (const r of t.routes) {
    const out = r.line.filter((p) => p[0] < 0 || p[0] > t.W || p[1] < 90 || p[1] > t.H);
    expect.soft(out.length, `${what}: the entire route to ${VENUE.get(r.id)!.name} is shown`).toBe(0);
  }
}
/** Each highlighted route's venue has its street labelled with the building number, on screen. */
function venueLabels(t: Snapshot) {
  for (const r of t.routes) {
    const v = VENUE.get(r.id)!, no = v.address.split(' ')[0];
    const g = t.signs.find((x) => x.text.startsWith(`${no} `));
    expect.soft(g, `${v.name}: street label with number ${no}`).toBeTruthy();
    if (g) {
      expect.soft(g.x >= -1 && g.x + g.w <= t.W + 1, `${v.name}: label "${g.text}" on screen`).toBe(true);
      const at = t.items.find((i) => i.id === r.id)!.at;
      expect.soft(Math.hypot(g.center[0] - at[0], g.center[1] - at[1]), `${v.name}: label near the dot`).toBeLessThan(190);
    }
  }
}

const routeOpacity = (page: P) => page.evaluate(() => (window as any).__tunedin.engine.map.getPaintProperty('route', 'line-opacity'));

test('tap a dot: details on the map card, no sheet, entire route in view, venue street labelled', async ({ page, isMobile }, info) => {
  const s0 = await snapshot(page);
  await shot(page, info, 'card-composition');
  const ids = s0.items.filter((i) => !i.here).map((i) => i.id);
  const more = s0.dots.filter((d) => !d.comp && d.at[1] > 160 && d.at[1] < s0.H - 90 && d.at[0] > 10 && d.at[0] < s0.W - 10
    && !s0.cards.some((c) => d.at[0] > c.x - 24 && d.at[0] < c.x + c.w + 24 && d.at[1] > c.y - 24 && d.at[1] < c.y + c.h + 24)).slice(0, 1).map((d) => d.id);
  for (const [k, id] of [...more, ...ids].entries()) {
    if (k) {
      const seq = (await snapshot(page)).layoutSeq;
      await page.locator('#page-map .dcard').getByRole('button', { name: 'Close' }).click();
      await waitComposed(page, seq);
    }
    const s = await snapshot(page);
    const card = await tapVenue(page, s, id, isMobile);
    const name = VENUE.get(id)!.name;
    await expect(page.locator('#page-map .sheet'), 'no bottom sheet').toHaveCount(0);
    const t = await snapshot(page);
    wholeRoutes(t, name);
    venueLabels(t);
    const c = t.cards[0];
    expect.soft(c.x >= 0 && c.y >= 0 && c.x + c.w <= t.W && c.y + c.h <= t.H, `${name}: card on screen`).toBe(true);
    expect.soft(c.w * c.h, `${name}: card under a quarter of the map`).toBeLessThan(t.W * t.H * 0.25);
    for (const r of await chromeRects(page)) expect.soft(rectsIntersect(r, c), `${name}: card clear of the controls`).toBe(false);
    expect.soft(cardOverlaps(t).hard, `${name}: card covers no route or dot of its own`).toEqual([]);
    const v = t.items[0].at;
    expect.soft(v[0] > 0 && v[0] < t.W && v[1] > 0 && v[1] < t.H, `${name}: venue on screen`).toBe(true);
    const pts = [t.origin!, ...t.routes[0].line];
    const cx = (Math.min(...pts.map((p) => p[0])) + Math.max(...pts.map((p) => p[0]))) / 2;
    if (!t.tubes.length) expect.soft(Math.abs(cx - t.W / 2), `${name}: route centred left to right`).toBeLessThan(t.W * 0.12);
    expect.soft(await card.locator('.dcard-ev').count()).toBeGreaterThan(0);
    info.annotations.push({ type: 'tap', description: `${name}: zoom ${s.camera.zoom.toFixed(2)} → ${t.camera.zoom.toFixed(2)}, card ${c.w}×${c.h} in ${t.W}×${t.H}` });
    await shot(page, info, `card-tap-${k}`);
  }
  await page.locator('#page-map .dcard').focus();
  await page.keyboard.press('Escape');
  await expect(page.locator('#page-map .dcard')).toBeHidden();
});

test('the highlighted route stays while the map is panned and zoomed', async ({ page, isMobile }, info) => {
  const s = await snapshot(page);
  const id = s.items.find((i) => !i.here)!.id;
  await tapVenue(page, s, id, isMobile);
  const same = async (what: string) => {
    const t = await snapshot(page);
    expect(t.shown && t.items.length === 1 && t.items[0].id === id && t.routes.length === 1, `${what}: route kept`).toBe(true);
    expect(await routeOpacity(page), `${what}: route drawn`).toBe(1);
    expect(await page.locator('.map-overlay').evaluate((e) => getComputedStyle(e).opacity), `${what}: card and labels drawn`).toBe('1');
    await expect(page.locator('#page-map .dcard')).toHaveCount(1);
    return t;
  };
  await drag(page, 90, -60);
  await same('pan');
  await shot(page, info, 'card-after-pan');
  const box = (await page.locator('#page-map .map-root').boundingBox())!;
  await page.mouse.move(box.x + 24, box.y + box.height * 0.8);
  if (!isMobile) for (const d of [600, -900]) {
    const z = (await snapshot(page)).camera.zoom;
    await page.mouse.wheel(0, d);
    await page.waitForTimeout(1500);
    const t = await same(`wheel ${d}`);
    expect(Math.abs(t.camera.zoom - z)).toBeGreaterThan(0.2);
  } else {
    // double tap on empty map zooms in; its first tap must not close the route
    const z = (await snapshot(page)).camera.zoom;
    const p = [box.x + 24, box.y + box.height * 0.8] as const;
    await page.touchscreen.tap(...p);
    await page.touchscreen.tap(...p);
    await page.waitForTimeout(1500);
    const t = await same('double tap');
    expect(t.camera.zoom, 'double tap zoomed in').toBeGreaterThan(z + 0.5);
  }
  await shot(page, info, 'card-after-zoom');
  // another venue replaces it
  const seq = (await snapshot(page)).layoutSeq;
  await page.getByRole('button', { name: 'Reset view' }).click();
  await waitComposed(page, seq);
  await expect(page.locator('#page-map .dcard')).toHaveCount(0);
});

test('subway tubes keep their size on screen while zooming', async ({ page }, info) => {
  const s = await snapshot(page);
  // a venue far enough away for a train
  const far = VENUE.get([...new Set(EVENTS.filter((e) => todayIds(NOW).has(e.id)).map((e) => e.v))]
    .map((id) => ({ id, d: metersBetween([VENUE.get(id)!.lon, VENUE.get(id)!.lat], [ASTOR.longitude, ASTOR.latitude]) }))
    .filter((x) => x.d > 1800 && x.d < 3500).sort((a, b) => a.d - b.d)[0].id)!;
  await page.evaluate((id) => (window as any).__tunedin.engine.o.onTapVenue(id), far.id);
  await page.waitForFunction(([id, seq]) => { const t = (window as any).__tunedin.snapshot(); return t.layoutSeq > seq && t.items[0].id === id && t.tubes.length > 0 && t.tubePx > 0; }, [far.id, s.layoutSeq] as const, { timeout: 30_000 });
  await settle(page);
  await shot(page, info, 'tubes-0');
  const mid = await page.evaluate(() => { const e = (window as any).__tunedin.engine; const c = e.tubeSpecs[0].coords; return { c: c[Math.floor(c.length / 2)], n: JSON.stringify(e.tubeNudges), z: e.map.getZoom() }; });
  for (const dz of [0.2, 0.9, 2, -1, -2]) {
    const px = await page.evaluate(async ({ c, z }) => {
      const m = (window as any).__tunedin.engine.map;
      const seen: number[] = [];
      const on = () => seen.push((window as any).__tunedin.snapshot().tubePx);
      m.on('render', on);
      m.easeTo({ center: c, zoom: z, duration: 500 }, { originalEvent: new Event('wheel') });
      await new Promise((r) => m.once('moveend', () => setTimeout(r, 1200)));
      m.off('render', on);
      return [Math.min(...seen), Math.max(...seen), seen.length];
    }, { c: mid.c, z: mid.z + dz });
    expect(px[0], `zoom ${dz}: thinnest`).toBeGreaterThan(8.9);
    expect(px[1], `zoom ${dz}: thickest`).toBeLessThan(9.1);
    expect(await page.evaluate(() => JSON.stringify((window as any).__tunedin.engine.tubeNudges)), 'the tube does not shift').toBe(mid.n);
    await shot(page, info, `tubes-${dz}`);
  }
});

test('far venues and searches show entire routes with the venue streets labelled', async ({ page }, info) => {
  test.setTimeout(240_000);
  const at = (id: string) => metersBetween([VENUE.get(id)!.lon, VENUE.get(id)!.lat], [ASTOR.longitude, ASTOR.latitude]);
  const ids = [...new Set(EVENTS.filter((e) => todayIds(NOW).has(e.id)).map((e) => e.v))].sort((a, b) => at(a) - at(b));
  for (const [k, f] of [0.3, 0.6, 0.97].entries()) {
    const id = ids[Math.floor(ids.length * f)];
    const seq = (await snapshot(page)).layoutSeq;
    await page.evaluate((id) => (window as any).__tunedin.engine.o.onTapVenue(id), id);
    await page.waitForFunction(([id, seq]) => { const t = (window as any).__tunedin; const x = t.snapshot(); return x.layoutSeq > seq && x.items[0]?.id === id && x.routes.length === 1 && !t.engine.map.isMoving(); }, [id, seq] as const, { timeout: 30_000 });
    await settle(page);
    const t = await snapshot(page);
    wholeRoutes(t, 'tap'); venueLabels(t);
    await shot(page, info, `route-far-${k}`);
  }
  const input = page.getByRole('searchbox', { name: 'Search venues or NYC addresses' });
  for (const [k, q] of ['Williamsburg', VENUE.get(ids[Math.floor(ids.length * 0.6)])!.name].entries()) {
    const seq = (await snapshot(page)).layoutSeq;
    await input.fill(q);
    await page.locator('.map-suggest-item', { hasText: k ? q : 'Bedford Avenue' }).first().click();
    await page.waitForTimeout(1500);
    await waitComposed(page, seq);
    await page.waitForTimeout(1500);
    const t = await snapshot(page);
    wholeRoutes(t, `search ${q}`); venueLabels(t);
    await shot(page, info, `route-search-${k}`);
  }
});
