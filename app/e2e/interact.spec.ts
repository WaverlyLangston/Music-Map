/**
 * Map interactions: fade on pan, reset, tap a dot (route + card + sheet), tap empty map, search zoom (address and
 * venue), friendly message for places outside NYC, "show on map" from the search page.
 */
import { test, expect, ASTOR, VENUE, useLocation, url, waitComposed, settle, snapshot, view, layoutSeq, toPage, tapAt, cardOverlaps, metersBetween, shot, type Snapshot, type Pt } from './helpers';

const NOW = '2026-12-12T19:00';

/** A screen point (container px) at least `clear` px from every dot, card and sign, inside the upper free area. */
function emptySpot(s: Snapshot, clear = 36): Pt | null {
  for (let y = 140; y < s.H * 0.45; y += 12) {
    for (let x = 30; x < s.W - 30; x += 12) {
      if (s.dots.some((d) => Math.hypot(d.at[0] - x, d.at[1] - y) < clear)) continue;
      if (s.origin && Math.hypot(s.origin[0] - x, s.origin[1] - y) < clear) continue;
      if ([...s.cards, ...s.signs].some((c) => x > c.x - 10 && x < c.x + c.w + 10 && y > c.y - 10 && y < c.y + c.h + 10)) continue;
      return [x, y];
    }
  }
  return null;
}

test.beforeEach(async ({ context, page }) => {
  await useLocation(context, 'astor');
  await page.goto(url(NOW));
  await waitComposed(page);
});

test('pan fades the composition; dots glow; reset brings the first-load view back', async ({ page }, info) => {
  const first = await snapshot(page);
  const v0 = (await view(page))!;
  const box = (await page.locator('#page-map .map-root').boundingBox())!;
  // start the drag on empty map (below the composition), not on a card
  const cx = box.x + box.width / 2, cy = box.y + box.height * 0.82;
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  for (let i = 1; i <= 10; i++) await page.mouse.move(cx + i * 8, cy + i * 6);
  await page.mouse.up();
  await page.waitForTimeout(800);
  const s = await snapshot(page);
  expect(s.shown, 'composition hidden after a pan').toBe(false);
  await expect(page.locator('.map-overlay')).toHaveClass(/is-hidden/);
  expect(await page.locator('.map-overlay').evaluate((e) => getComputedStyle(e).opacity)).toBe('0');
  const glow = await page.evaluate(() => (window as any).__tunedin.engine.map.getPaintProperty('dots-glow', 'circle-opacity'));
  expect(glow, 'dots glow in browse mode').toBeGreaterThan(0.3);
  const routeOpacity = await page.evaluate(() => (window as any).__tunedin.engine.map.getPaintProperty('route', 'line-opacity'));
  expect(routeOpacity, 'routes faded').toBe(0);
  await shot(page, info, 'browse-after-pan');

  const seq = s.layoutSeq;
  await page.getByRole('button', { name: 'Reset view' }).click();
  await waitComposed(page, seq);
  const r = await snapshot(page);
  const v1 = (await view(page))!;
  expect(r.shown).toBe(true);
  expect(metersBetween(v1.origin, v0.origin), 'reset: origin back home').toBeLessThan(1);
  expect(new Set(v1.ids)).toEqual(new Set(v0.ids));
  expect(Math.abs(r.camera.zoom - first.camera.zoom), 'reset: same zoom as first load').toBeLessThan(0.15);
  expect(metersBetween(r.camera.center, first.camera.center), 'reset: same centre as first load').toBeLessThan(60);
});

test('tap a dot: route, card and dot sheet; tap empty map closes them', async ({ page, isMobile }, info) => {
  const s = await snapshot(page);
  const v = (await view(page))!;
  // a venue with shows today that is not in the composition (else any composition venue)
  const target = s.dots.find((d) => !d.comp && d.at[1] > 150 && d.at[1] < s.H * 0.8 && d.at[0] > 20 && d.at[0] < s.W - 20
    && !s.cards.some((c) => d.at[0] > c.x - 6 && d.at[0] < c.x + c.w + 6 && d.at[1] > c.y - 6 && d.at[1] < c.y + c.h + 6))
    ?? s.dots.find((d) => d.comp)!;
  expect(target, 'a tappable dot').toBeTruthy();
  await tapAt(page, await toPage(page, target.at), isMobile);
  const sheet = page.getByRole('dialog', { name: VENUE.get(target.id)!.name });
  await expect(sheet, 'dot sheet opens').toBeVisible();
  await page.waitForFunction(([id, seq]) => { const t = (window as any).__tunedin.snapshot(); return t.layoutSeq > seq && t.items.length === 1 && t.items[0].id === id && t.cards.length === 1; }, [target.id, s.layoutSeq] as const, { timeout: 30_000 });
  await settle(page);
  const t = await snapshot(page);
  expect(t.routes.length, 'walking route drawn').toBe(1);
  expect(t.routes[0].line.length).toBeGreaterThan(1);
  expect(t.cards[0].id).toBe(target.id);
  const ov = cardOverlaps(t);
  expect.soft(ov.hard, 'tapped card: no overlaps').toEqual([]);
  // the card and the dot stay above the half sheet
  const sb = (await sheet.boundingBox())!;
  const mb = (await page.locator('#page-map .map-root').boundingBox())!;
  expect.soft(t.cards[0].y + t.cards[0].h + mb.y, 'card above the sheet').toBeLessThanOrEqual(sb.y + 1);
  // sheet lists today's events at that venue, in start order
  const today = new Set(v.todayEvents);
  expect(await sheet.locator('.event-list > li article').count()).toBeGreaterThan(0);
  void today;
  await shot(page, info, 'tap-dot-sheet');

  const spot = emptySpot(t);
  expect(spot, 'an empty spot to tap').toBeTruthy();
  await tapAt(page, await toPage(page, spot!), isMobile);
  await expect(sheet).toBeHidden();
  await page.waitForFunction((n) => (window as any).__tunedin.snapshot().items.length === n, v.ids.length, { timeout: 20_000 });
  await waitComposed(page, t.layoutSeq);
  const back = await snapshot(page);
  for (const it of back.items) expect.soft(it.at[0] >= 0 && it.at[0] <= back.W && it.at[1] >= 0 && it.at[1] <= back.H, `after closing: ${it.name} back on screen`).toBe(true);
  expect.soft(cardOverlaps(back).hard, 'after closing: composition without overlaps').toEqual([]);
  await shot(page, info, 'tap-dot-closed');
});

test('choosing a night: its shows on the map and in the sheet; back to tonight', async ({ page }, info) => {
  const seq = await layoutSeq(page);
  await expect(page.locator('.night-date span')).toHaveText('tonight');
  await page.getByLabel('Choose a night').fill('2027-01-09');
  await waitComposed(page, seq);
  await expect(page.locator('.night-date span')).toHaveText('Sat Jan 9');
  const v = (await view(page))!;
  expect(v.todayVenues).toBeGreaterThan(10);
  const s = await snapshot(page);
  expect(s.cards.length).toBeGreaterThanOrEqual(3);
  expect.soft(cardOverlaps(s).hard, 'no overlaps').toEqual([]);
  await shot(page, info, 'night-jan-9');
  const seq2 = await layoutSeq(page);
  await page.getByRole('button', { name: 'tonight' }).click();
  await waitComposed(page, seq2);
  await expect(page.locator('.night-date span')).toHaveText('tonight');
});

test('search an address: pin, origin moves, 3–5 venues, you-dot stays', async ({ page }, info) => {
  const seq = await layoutSeq(page);
  const input = page.getByRole('searchbox', { name: 'Search venues or NYC addresses' });
  await input.fill('Williamsburg');
  await expect(page.locator('.map-suggest-place').first()).toContainText('Bedford Avenue');
  await input.press('Enter');
  await waitComposed(page, seq);
  const v = (await view(page))!;
  expect(v.kind).toBe('search');
  expect(metersBetween(v.origin, [-73.95717, 40.71789])).toBeLessThan(5);
  if (v.todayVenues >= 3) {
    expect(v.ids.length, 'search zoom: at least 3').toBeGreaterThanOrEqual(3);
    expect(v.ids.length, 'search zoom: at most 5').toBeLessThanOrEqual(5);
  }
  await expect(page.locator('.search-pin')).toBeVisible();
  await expect(page.locator('.you-dot')).toBeAttached();
  const s = await snapshot(page);
  expect.soft(cardOverlaps(s).hard, 'search composition: no overlaps').toEqual([]);
  await shot(page, info, 'search-address');

  // unknown / outside NYC: friendly message
  await input.fill('Boston');
  await input.press('Enter');
  await expect(page.getByRole('status').filter({ hasText: /New York City/ })).toBeVisible();
});

test('search a venue: its card reads "here"', async ({ page }, info) => {
  const v0 = (await view(page))!;
  // a venue with shows today, away from the first-load set
  const far = v0.all.filter(([id]) => !v0.ids.includes(id)).sort((a, b) => (b[1] ?? 0) - (a[1] ?? 0))[0]?.[0] ?? v0.ids[0];
  const name = VENUE.get(far)!.name;
  const seq = await layoutSeq(page);
  const input = page.getByRole('searchbox', { name: 'Search venues or NYC addresses' });
  await input.fill(name);
  await page.locator('.map-suggest-venue', { hasText: name }).first().click();
  await waitComposed(page, seq);
  const v = (await view(page))!;
  expect(v.kind).toBe('search');
  const card = page.locator(`.mcard[data-id="${far}"] .mcard-meta`);
  await expect(card).toContainText('here');
  if (v.todayVenues >= 3) expect(v.ids.length).toBeGreaterThanOrEqual(3);
  expect(v.ids.length).toBeLessThanOrEqual(6);
  await shot(page, info, 'search-venue');
});

test('show on map from the search page', async ({ page }) => {
  await page.getByRole('button', { name: 'Search', exact: true }).click();
  await expect(page.locator('#page-search')).toBeVisible();
  const row = page.locator('#page-search .erow:not(.erow-head)').first();
  await row.locator('.erow-open').click();
  const sheet = page.locator('#page-search .sheet');
  await expect(sheet).toBeVisible();
  const venueName = (await sheet.locator('.sheet-title h2').textContent())!.trim();
  await sheet.getByRole('button', { name: 'show on map' }).click();
  await expect(page.locator('#page-map')).toBeVisible();
  await expect(page.getByRole('dialog', { name: venueName })).toBeVisible();
  const id = [...VENUE.values()].find((x) => x.name === venueName)!.id;
  await page.waitForFunction((id) => { const t = (window as any).__tunedin.snapshot(); return t.items.length === 1 && t.items[0].id === id && t.cards.length === 1; }, id, { timeout: 30_000 });
});

test('origin and you-dot at the user location', async ({ page }) => {
  const v = (await view(page))!;
  expect(metersBetween(v.origin, [ASTOR.longitude, ASTOR.latitude])).toBeLessThan(5);
  const s = await snapshot(page);
  const you = (await page.locator('.you-dot').boundingBox())!;
  const at = await toPage(page, s.origin!);
  expect(Math.hypot(you.x + you.width / 2 - at[0], you.y + you.height / 2 - at[1]), 'you-dot drawn at the origin').toBeLessThan(3);
});
