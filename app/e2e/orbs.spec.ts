/** The orb view (Waverly, 2026-12-29), behind ?orbs=1: opening, looking around, cards, the third colour, reset, route. */
import { test, expect, useLocation, url, waitComposed, snapshot, tapAt, shot, smallText, todayIds, EVENTS } from './helpers';
import AxeBuilder from '@axe-core/playwright';

const NOW = '2026-12-12T19:00';
type P = import('@playwright/test').Page;
interface Dbg { frames: number; cam: { t: number[]; yaw: number; pitch: number; dist: number }; orbs: { id: string; color: number[]; at: { x: number; y: number; r: number; depth: number; fade: number } | null }[] }
const dbg = (page: P): Promise<Dbg> => page.evaluate(() => (window as any).__orbs.debug());
const W = (page: P) => page.viewportSize()!.width;

async function openOrbs(page: P) {
  await page.getByRole('button', { name: 'See the shows as orbs in space' }).click();
  await page.waitForFunction(() => !!(window as any).__orbs);
  await page.waitForTimeout(2200);
}
/** A venue orb on screen with no other near it. */
function freeOrb(d: Dbg, w: number, skip = '') {
  return d.orbs.find((o) => o.id && o.id !== skip && o.at && o.at.fade === 1 && o.at.x > 30 && o.at.x < w - 80 && o.at.y > 90 && o.at.y < 620
    && d.orbs.every((q) => q === o || !q.at || Math.hypot(q.at.x - o.at!.x, q.at.y - o.at!.y) > 34))!;
}
async function drag(page: P, dx: number, dy: number, button: 'left' | 'right' = 'left') {
  const { x, y } = (await dbg(page)).orbs[0].at!; // from the main orb: no card covers it
  await page.mouse.move(x, y);
  await page.mouse.down({ button });
  for (let i = 1; i <= 10; i++) await page.mouse.move(x + (dx * i) / 10, y + (dy * i) / 10);
  await page.waitForTimeout(120);
  await page.mouse.up({ button });
}

test.beforeEach(async ({ context, page }) => {
  await useLocation(context, 'astor');
  await page.goto(url(NOW, '&orbs=1'));
  await waitComposed(page);
});

test('orbs: opens with one orb per venue, tap, third colour, reset, back', async ({ page, isMobile }, info) => {
  test.slow(); // software drawing in CI
  const before = await snapshot(page);
  await openOrbs(page);
  const d = await dbg(page);
  const venues = new Set(EVENTS.filter((e) => todayIds(NOW).has(e.id)).map((e) => e.v));
  expect(new Set(d.orbs.map((o) => o.id).filter(Boolean))).toEqual(venues);
  const main = d.orbs[0].at!;
  expect(Math.abs(main.x - W(page) / 2)).toBeLessThan(3);
  await shot(page, info, 'orbs-open');
  const inView = d.orbs.filter((o) => o.id && o.at && o.at.fade > 0.35 && o.at.x > 0 && o.at.x < W(page) && o.at.y > 0 && o.at.y < page.viewportSize()!.height - 60).length;
  expect(inView).toBeGreaterThanOrEqual(4);
  expect(await smallText(page, '.orb-view')).toEqual([]);

  // read again: the view has been drifting (wait for an orb to stand clear of the others)
  await expect.poll(async () => !!freeOrb(await dbg(page), W(page)), { timeout: 30_000 }).toBe(true);
  const a = freeOrb(await dbg(page), W(page));
  await tapAt(page, [a.at!.x, a.at!.y], isMobile);
  const card = page.locator('.orb-view .dcard');
  await expect(card).toBeVisible();
  await page.waitForTimeout(1200);
  await shot(page, info, 'orbs-card');
  const box = (await card.boundingBox())!;
  expect(box.x).toBeGreaterThanOrEqual(8);
  expect(box.x + box.width).toBeLessThanOrEqual(W(page) - 8);
  const m = (await dbg(page)).orbs[0].at!;
  expect(m.x > box.x && m.x < box.x + box.width && m.y > box.y && m.y < box.y + box.height, 'the card leaves the main orb in view').toBe(false);
  const axe = await new AxeBuilder({ page }).include('.orb-view').analyze();
  expect(axe.violations.filter((v) => ['serious', 'critical'].includes(v.impact ?? ''))).toEqual([]);

  // a tap elsewhere closes it; the orb takes the third colour
  await tapAt(page, [m.x, m.y], isMobile);
  await expect(card).toHaveCount(0);
  await page.waitForTimeout(1500);
  await shot(page, info, 'orbs-touched');
  const again = (await dbg(page)).orbs.find((o) => o.id === a.id)!.at!;
  await tapAt(page, [again.x, again.y], isMobile);
  await expect(card).toBeVisible();

  await drag(page, 90, 20);
  await expect(card).toHaveCount(0);
  await page.waitForTimeout(1500);
  const t = await dbg(page);
  const color = (x: Dbg, id: string) => x.orbs.find((o) => o.id === id)!.color;
  const other = t.orbs.find((o) => o.id && o.id !== a.id)!;
  expect(color(t, a.id)[1]).toBeLessThan(0.6); // dusty rose, not white
  expect(other.color[1]).toBeGreaterThan(0.85);
  expect(t.cam.yaw).not.toBeCloseTo(d.cam.yaw, 1);
  await shot(page, info, 'orbs-turned');

  await drag(page, -120, 60, 'right');
  expect(Math.hypot(...(await dbg(page)).cam.t)).toBeGreaterThan(2);
  await page.getByRole('region', { name: /in space/ }).getByRole('button', { name: 'Reset view' }).click();
  await page.waitForTimeout(1400);
  const r = await dbg(page);
  expect(Math.hypot(...r.cam.t)).toBeLessThan(0.01);
  expect(r.cam.dist).toBeCloseTo(d.cam.dist, 1);
  expect(color(r, a.id)).toEqual(color(t, a.id)); // still the third colour

  await page.goBack();
  await expect(page.locator('.orb-view')).toHaveCount(0);
  const after = await snapshot(page);
  expect(after.camera).toEqual(before.camera);
  expect(after.items.map((i) => i.id)).toEqual(before.items.map((i) => i.id));
});

test('orbs: show route on map', async ({ page, isMobile }, info) => {
  await openOrbs(page);
  const a = freeOrb(await dbg(page), W(page));
  await tapAt(page, [a.at!.x, a.at!.y], isMobile);
  await page.getByRole('button', { name: /show route on map/ }).click();
  await expect(page.locator('.orb-view')).toHaveCount(0);
  await page.waitForFunction((id) => { const s = (window as any).__tunedin.snapshot(); return s.items.length === 1 && s.items[0].id === id && s.routes.length === 1; }, a.id, { timeout: 30_000 });
  await page.waitForTimeout(1500);
  await shot(page, info, 'orbs-route');
});

test('orbs: two fingers travel and pinch', async ({ page, isMobile }) => {
  test.skip(!isMobile, 'touch only');
  await openOrbs(page);
  const d = await dbg(page);
  const cdp = await page.context().newCDPSession(page);
  const send = (type: 'touchStart' | 'touchMove' | 'touchEnd', pts: number[][]) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: pts.map(([x, y], id) => ({ x, y, id })) });
  await send('touchStart', [[150, 400], [230, 400]]);
  for (let i = 1; i <= 8; i++) await send('touchMove', [[150 - i * 8, 400 + i * 6], [230 - i * 8, 400 + i * 6]]);
  await send('touchEnd', []);
  const s = await dbg(page);
  expect(Math.hypot(...s.cam.t)).toBeGreaterThan(1);
  expect(s.cam.yaw).toBeCloseTo(d.cam.yaw, 1);
  await send('touchStart', [[160, 400], [230, 400]]);
  for (let i = 1; i <= 8; i++) await send('touchMove', [[160 - i * 8, 400], [230 + i * 8, 400]]);
  await send('touchEnd', []);
  expect((await dbg(page)).cam.dist).toBeLessThan(s.cam.dist * 0.7);
});

test('orbs: a searched address is the main orb', async ({ page }, info) => {
  const box = page.getByRole('searchbox').or(page.getByRole('combobox')).or(page.locator('.map-search input')).first();
  await box.fill('West 125 Street');
  await box.press('Enter');
  await page.waitForFunction(() => (window as any).__tunedin.view()?.kind === 'search', null, { timeout: 30_000 });
  await openOrbs(page);
  await expect(page.locator('.orb-caption')).toContainText('around West 125 Street');
  await shot(page, info, 'orbs-search');
});

test('orbs: no button without the test link', async ({ page }) => {
  await page.goto(url(NOW));
  await waitComposed(page);
  await expect(page.locator('.map-orbs')).toHaveCount(0);
});
