/**
 * Map search (Waverly, 2026-12-23): a venue, or an address where a venue is, shows that venue's card and the route from
 * the user, as if its dot was tapped; without an event that night the card says so. Any other address: the 3 nearest.
 */
import { test, expect, useLocation, url, waitComposed, settle, snapshot, shot, metersBetween, todayIds, ASTOR, EVENTS, VENUE, type Venue } from './helpers';

const NOW = '2026-12-12T19:00';
type P = import('@playwright/test').Page;
const tonight = new Set(EVENTS.filter((e) => todayIds(NOW).has(e.id)).map((e) => e.v));
const byName = (n: string) => [...VENUE.values()].find((v) => v.name === n)!;
const dist = (v: Venue) => metersBetween([v.lon, v.lat], [ASTOR.longitude, ASTOR.latitude]);
const input = (page: P) => page.getByRole('searchbox', { name: 'Search venues or NYC addresses' });

/** One geocoder answer for the next searches. */
async function geocode(page: P, label: string, lon: number, lat: number) {
  await page.context().route('https://geosearch.planninglabs.nyc/**', (r) => r.fulfill({ status: 200, contentType: 'application/json', headers: { 'access-control-allow-origin': '*' },
    body: JSON.stringify({ features: [{ geometry: { coordinates: [lon, lat] }, properties: { label: `${label}, USA` } }] }) }));
}
async function shown(page: P, v: Venue) {
  await page.waitForFunction((id) => { const t = (window as any).__tunedin; const x = t.snapshot(); return x.items.length === 1 && x.items[0].id === id && x.routes.length === 1 && x.cards.length === 1 && !t.engine.map.isMoving(); }, v.id, { timeout: 30_000 });
  await settle(page);
  const s = await snapshot(page);
  expect(metersBetween(s.camera.center, [v.lon, v.lat])).toBeLessThan(20_000);
  for (const p of s.routes[0].line) if (p[0] < 0 || p[0] > s.W || p[1] < 0 || p[1] > s.H) throw new Error(`${v.name}: route off screen`);
  const g = s.signs.find((x) => x.text.startsWith(`${v.address.split(' ')[0]} `))!, c = s.cards[0];
  expect(g, 'venue street labelled').toBeTruthy();
  expect(g.center[0] > c.x && g.center[0] < c.x + c.w && g.center[1] > c.y && g.center[1] < c.y + c.h, `${g.text}: not under the card`).toBe(false);
  await expect(page.locator('#page-map .dcard h2')).toHaveText(v.name);
  await expect(page.locator('.you-dot')).toBeVisible();
  await expect(page.locator('.search-pin')).toHaveCount(0);
  return page.locator('#page-map .dcard');
}

test.beforeEach(async ({ context, page }) => {
  await useLocation(context, 'astor');
  await page.goto(url(NOW));
  await waitComposed(page);
});

test('a venue by name: its card and the route from the user; closing brings the first routes back', async ({ page }, info) => {
  const first = (await snapshot(page)).items.map((i) => i.id).sort();
  const v = [...tonight].map((id) => VENUE.get(id)!).filter((x) => dist(x) > 1500).sort((a, b) => dist(a) - dist(b))[0];
  await input(page).fill(v.name);
  await page.locator('.map-suggest-venue', { hasText: v.name }).first().click();
  const card = await shown(page, v);
  expect(await card.locator('.dcard-ev').count()).toBeGreaterThan(0);
  await shot(page, info, 'search-venue');
  await card.getByRole('button', { name: 'Close' }).click();
  await page.waitForFunction((n) => (window as any).__tunedin.snapshot().items.length === n, first.length, { timeout: 20_000 });
  expect((await snapshot(page)).items.map((i) => i.id).sort()).toEqual(first);
});

test('an address where a venue is: that venue; typed address suggests it', async ({ page }, info) => {
  const v = byName('Webster Hall');
  await geocode(page, '125 EAST 11 STREET, New York, NY', v.lon + 0.0002, v.lat);
  await input(page).fill('125 e 11th');
  await expect(page.locator('.map-suggest-venue').first()).toHaveText('Webster Hall');
  await input(page).fill('125 East 11th Street');
  await input(page).press('Enter');
  const card = await shown(page, v);
  expect(await card.locator('.dcard-ev').count()).toBeGreaterThan(0);
  await shot(page, info, 'search-venue-address');
});

test('a venue without an event: route, and the card says so; the chosen night counts', async ({ page }, info) => {
  // no event tonight, but one on a later night
  const later = new Map<string, string>();
  for (const e of EVENTS) if (!EVENTS.some((x) => x.v === e.v && x.date === '2026-12-12') && !tonight.has(e.v) && e.date >= '2026-12-14' && e.date <= '2026-12-30' && e.startAt && e.startAt.slice(0, 10) === e.date) later.set(e.v, e.date);
  const v = [...later.keys()].map((id) => VENUE.get(id)!).sort((a, b) => dist(a) - dist(b))[0];
  await geocode(page, v.address, v.lon, v.lat);
  await input(page).fill(v.address);
  await input(page).press('Enter');
  const card = await shown(page, v);
  await expect(card.locator('.dcard-none')).toContainText('No event today');
  await expect(card.locator('.dcard-next')).toContainText('next: ');
  const box = (await card.boundingBox())!;
  expect(box.height, 'a small card').toBeLessThan(170);
  await expect(card.locator('.dcard-ev')).toHaveCount(0);
  await shot(page, info, 'search-no-event');
  // the night changes: the searched venue stays, with that night's shows
  const seq = (await snapshot(page)).layoutSeq;
  await page.getByLabel('Choose a night').fill(later.get(v.id)!);
  await page.waitForFunction((n) => (window as any).__tunedin.snapshot().layoutSeq > n, seq);
  await shown(page, v);
  await expect(card.locator('.dcard-ev').first()).toBeVisible();
  await shot(page, info, 'search-no-event-other-night');
});

test('another address: the 3 nearest from there; then a venue is routed from the user again', async ({ page }, info) => {
  const seq = (await snapshot(page)).layoutSeq;
  await geocode(page, '345 GRAND STREET, New York, NY', -73.9913, 40.7176); // St. Mazie is 345 Grand St in Brooklyn
  await input(page).fill('345 Grand St Manhattan');
  await input(page).press('Enter');
  await page.waitForFunction((n) => { const x = (window as any).__tunedin.snapshot(); return x.layoutSeq > n && x.items.length === 3 && x.routes.length === 3; }, seq, { timeout: 30_000 });
  await settle(page);
  await expect(page.locator('.search-pin')).toBeVisible();
  await expect(page.locator('#page-map .dcard')).toHaveCount(0);
  await shot(page, info, 'search-address-3');
  const v = byName('Webster Hall');
  await input(page).fill(v.name);
  await page.locator('.map-suggest-venue', { hasText: v.name }).first().click();
  await shown(page, v);
  const s = await snapshot(page);
  const you = (await page.locator('.you-dot').boundingBox())!, map = (await page.locator('#page-map .map-root').boundingBox())!;
  expect(Math.hypot(you.x + you.width / 2 - map.x - s.origin![0], you.y + you.height / 2 - map.y - s.origin![1])).toBeLessThan(4);
});

test('a neighbourhood that a venue is named after: the place, not the venue', async ({ page }) => {
  const seq = (await snapshot(page)).layoutSeq;
  await geocode(page, 'Williamsburg, Brooklyn, NY', -73.9535, 40.7146);
  await input(page).fill('Williamsburg');
  await input(page).press('Enter');
  await page.waitForFunction((n) => { const x = (window as any).__tunedin.snapshot(); return x.layoutSeq > n && x.items.length === 3; }, seq, { timeout: 30_000 });
  await expect(page.locator('.search-pin')).toBeVisible();
  await expect(page.locator('#page-map .dcard')).toHaveCount(0);
});

test('no event today: the next show turns the map to its night; directions link', async ({ page }, info) => {
  const v = byName('Pangea');
  await input(page).fill(v.name);
  await page.locator('.map-suggest-venue', { hasText: v.name }).first().click();
  const card = await shown(page, v);
  await expect(card.locator('.dcard-dir')).toHaveAttribute('href', /maps/);
  const text = (await card.locator('.dcard-next').textContent())!;
  const day = /next: (\w+ \w+ \d+)/.exec(text)![1];
  const seq = (await snapshot(page)).layoutSeq;
  await card.locator('.dcard-next').click();
  await page.waitForFunction((n) => (window as any).__tunedin.snapshot().layoutSeq > n, seq);
  await shown(page, v);
  await expect(page.locator('.night-date span')).toHaveText(day);
  await expect(card.locator('.dcard-ev').first()).toBeVisible();
  await shot(page, info, 'search-next');
});

test('two venues at one address: both on the card, by address and by tap', async ({ page }, info) => {
  const [a, b] = [byName('Sony Hall'), byName('Paramount Times Square in Generator Hotel')];
  await geocode(page, '235 WEST 46 STREET, New York, NY', a.lon, a.lat);
  await input(page).fill('235 W 46 St');
  await input(page).press('Enter');
  const card = page.locator('#page-map .dcard');
  await expect(card.locator('h2')).toHaveCount(2, { timeout: 30_000 });
  expect(await card.locator('h2').allTextContents(), 'the sooner next show first').toEqual([a.name, b.name]);
  await settle(page);
  await shot(page, info, 'search-two-venues');
  // a night when both have a show: either dot shows both
  const nights = (id: string) => new Set(EVENTS.filter((e) => e.v === id && e.date > '2026-12-12').map((e) => e.date));
  const both = [...nights(a.id)].filter((d) => nights(b.id).has(d)).sort()[0];
  if (!both) return;
  await page.getByLabel('Choose a night').fill(both);
  await settle(page);
  await page.waitForTimeout(1500);
  await page.evaluate((id) => (window as any).__tunedin.engine.o.onTapVenue(id), a.id);
  await expect(card.locator('h2')).toHaveCount(2);
  await expect(card.locator('.dcard-none')).toHaveCount(0);
  await settle(page);
  await shot(page, info, 'tap-two-venues');
});

test('a known venue without listed events', async ({ page }, info) => {
  await input(page).fill('Café Carlyle');
  await page.locator('.map-suggest-venue', { hasText: 'Café Carlyle' }).first().click();
  const card = page.locator('#page-map .dcard');
  await expect(card.locator('.dcard-none')).toHaveText('No upcoming events listed', { timeout: 30_000 });
  await page.waitForFunction(() => (window as any).__tunedin.snapshot().routes.length === 1);
  await settle(page);
  await shot(page, info, 'search-quiet-venue');
});
