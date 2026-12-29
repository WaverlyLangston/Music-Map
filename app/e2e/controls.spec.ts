/**
 * Waverly's map edits of 2026-12-29: the date control keeps its place, train line labels are small and never overlap at
 * any zoom, a double click only zooms.
 */
import { test, expect, ASTOR, EVENTS, VENUE, useLocation, url, waitComposed, settle, snapshot, toPage, todayIds, metersBetween, shot } from './helpers';

const NOW = '2026-12-12T19:00';

test.beforeEach(async ({ context, page }) => {
  await useLocation(context, 'astor');
  await page.goto(url(NOW));
  await waitComposed(page);
});

test('the date control stays in the middle; quick taps on the arrow keep going forward', async ({ page }, info) => {
  const next = page.getByRole('button', { name: 'Next night' });
  const night = page.locator('.night');
  const a = (await night.boundingBox())!, arrow = (await next.boundingBox())!;
  expect(Math.abs(a.x + a.width / 2 - (await page.locator('.map-search-wrap').evaluate((e) => { const r = e.getBoundingClientRect(); return r.left + r.width / 2; }))), 'centred').toBeLessThan(1);
  const x = arrow.x + arrow.width / 2, y = arrow.y + arrow.height / 2;
  for (const day of ['Sun Dec 13', 'Mon Dec 14', 'Tue Dec 15']) {
    await page.mouse.click(x, y);
    await expect(page.locator('.night-date span')).toHaveText(day);
  }
  const back = page.getByRole('button', { name: 'back to tonight' });
  const b = (await night.boundingBox())!, t = (await back.boundingBox())!;
  expect(b.x).toBeCloseTo(a.x, 0); expect(b.width).toBeCloseTo(a.width, 0);
  expect(t.x, 'to the right').toBeGreaterThan(b.x + b.width);
  expect(t.x + t.width, 'on screen').toBeLessThanOrEqual(page.viewportSize()!.width);
  await shot(page, info, 'date-control');
  await back.click();
  await expect(page.locator('.night-date span')).toHaveText('tonight');
  expect((await night.boundingBox())!.x).toBeCloseTo(a.x, 0);
});

test('train line labels: small, shrinking with zoom, never overlapping', async ({ page }, info) => {
  test.setTimeout(300_000);
  const ids = [...new Set(EVENTS.filter((e) => todayIds(NOW).has(e.id)).map((e) => e.v))]
    .map((id) => ({ id, d: metersBetween([VENUE.get(id)!.lon, VENUE.get(id)!.lat], [ASTOR.longitude, ASTOR.latitude]) }))
    .filter((x) => x.d > 2500).sort((a, b) => a.d - b.d);
  let changes = 0;
  for (const f of [0, 0.25]) {
    const id = ids[Math.floor(ids.length * f)].id;
    const seq = (await snapshot(page)).layoutSeq;
    await page.evaluate((id) => (window as any).__tunedin.engine.o.onTapVenue(id), id);
    await page.waitForFunction(([id, seq]) => { const t = (window as any).__tunedin; const x = t.snapshot(); return x.layoutSeq > seq && x.items[0]?.id === id && !t.engine.map.isMoving(); }, [id, seq] as const, { timeout: 30_000 });
    await settle(page);
    await shot(page, info, `labels-${f}`);
    const start = (await snapshot(page)) as any;
    if (!start.badges.length) continue;
    if (start.tubes.length > 1) changes++;
    // zoom in and out on a station, looking at every frame
    const worst = await page.evaluate(async () => {
      const t = (window as any).__tunedin, m = t.engine.map, z0 = m.getZoom();
      const c = t.engine.circles[Math.min(1, t.engine.circles.length - 1)].at;
      let gap = Infinity; const sizes: number[] = [];
      const on = () => {
        const b = t.snapshot().badges;
        for (let i = 0; i < b.length; i++) for (let j = i + 1; j < b.length; j++) gap = Math.min(gap, Math.hypot(b[i].x - b[j].x, b[i].y - b[j].y) - b[i].w);
      };
      m.on('render', on);
      for (const dz of [0, 1, 2, -1.5]) {
        m.easeTo({ center: c, zoom: z0 + dz, duration: 400 }, { originalEvent: new Event('wheel') });
        await new Promise((r) => m.once('moveend', () => setTimeout(r, 500)));
        sizes.push(t.snapshot().badges[0].w);
      }
      m.off('render', on);
      return { gap, sizes };
    });
    expect(worst.gap, 'space between labels').toBeGreaterThan(0);
    expect(worst.sizes[0], 'smaller than the old 23 px').toBeLessThanOrEqual(15.1);
    expect(worst.sizes[1]).toBeLessThan(worst.sizes[0] * 0.8);
    expect(worst.sizes[2]).toBeLessThan(worst.sizes[0] * 0.6);
  }
  expect(changes, 'a route with a change of line was looked at').toBeGreaterThan(0);
});

test('double click zooms in and keeps the route; clicking another venue changes it', async ({ page, isMobile }) => {
  test.skip(isMobile, 'mouse only');
  const id = (await snapshot(page)).items[0].id;
  await page.evaluate((id) => (window as any).__tunedin.engine.o.onTapVenue(id), id);
  await expect(page.locator('#page-map .dcard')).toBeVisible();
  await settle(page);
  // far enough out that other venues' dots are in view
  await page.evaluate(() => (window as any).__tunedin.engine.map.jumpTo({ zoom: 13.4 }));
  await settle(page);
  for (const delay of [60, 420]) {
    const s = await snapshot(page);
    // empty map near a venue's dot (15–21 px away): one click there would open that venue
    let spot: [number, number] | null = null;
    for (const d of s.dots) for (const [dx, dy] of [[17, 0], [-17, 0], [0, 17], [0, -17]] as const) {
      const p: [number, number] = [d.at[0] + dx, d.at[1] + dy];
      if (spot || d.id === id || p[0] < 60 || p[0] > s.W - 60 || p[1] < 200 || p[1] > s.H - 120) continue;
      if (s.dots.some((o) => Math.hypot(o.at[0] - p[0], o.at[1] - p[1]) < 14)) continue;
      if (s.cards.some((c) => p[0] > c.x - 5 && p[0] < c.x + c.w + 5 && p[1] > c.y - 5 && p[1] < c.y + c.h + 5)) continue;
      spot = p;
    }
    expect(spot).toBeTruthy();
    const [x, y] = await toPage(page, spot!);
    await page.mouse.click(x, y);
    await page.waitForTimeout(delay);
    await page.mouse.down({ clickCount: 2 });
    await page.mouse.up({ clickCount: 2 });
    await page.waitForTimeout(1500);
    const t = await snapshot(page);
    expect(t.items.map((i) => i.id), `clicks ${delay} ms apart keep the route`).toEqual([id]);
    expect(t.camera.zoom, 'zoomed in').toBeGreaterThan(s.camera.zoom + 0.8);
    await page.evaluate((z) => (window as any).__tunedin.engine.map.jumpTo({ zoom: z }), s.camera.zoom);
    await settle(page);
  }
  // one click right on another venue's dot opens it
  const s = await snapshot(page);
  const other = s.dots.find((d) => d.id !== id && d.at[0] > 60 && d.at[0] < s.W - 60 && d.at[1] > 200 && d.at[1] < s.H - 120
    && !s.dots.some((o) => o !== d && Math.hypot(o.at[0] - d.at[0], o.at[1] - d.at[1]) < 14)
    && !s.cards.some((c) => d.at[0] > c.x - 5 && d.at[0] < c.x + c.w + 5 && d.at[1] > c.y - 5 && d.at[1] < c.y + c.h + 5))!;
  await page.mouse.click(...(await toPage(page, other.at)));
  await page.waitForFunction((id) => (window as any).__tunedin.snapshot().items[0]?.id === id, other.id);
});

test('header, card address, divider and menu bar (Waverly, 2026-12-29)', async ({ page, isMobile }, info) => {
  await expect(page).toHaveTitle('waves');
  const box = async (sel: string) => (await page.locator(sel).first().boundingBox())!;
  const logo = await box('#page-map .logo'), bar = await box('#page-map .searchbar'), night = await box('.night');
  expect(logo.height).toBeCloseTo(20, 0); expect(logo.y + logo.height / 2, 'level with the search bar').toBeCloseTo(bar.y + bar.height / 2, 0);
  expect(bar.height).toBeCloseTo(44, 0);
  expect(bar.x - logo.x - logo.width, 'as far from the name as the name is from the edge').toBeCloseTo(16, 0);
  expect(bar.x, 'search right of the name').toBeGreaterThan(logo.x + logo.width);
  expect(bar.width).toBeGreaterThan(130);
  expect(night.y).toBeLessThan(80);
  expect((await box('.navbar')).height).toBeLessThanOrEqual(43);
  await shot(page, info, 'header');
  // small cards: time, address, then the walk
  const s = await snapshot(page);
  for (const c of s.cards) {
    const card = page.locator(`.mcard[data-id="${c.id}"]`);
    const parts = await card.locator('> div').evaluateAll((l) => l.map((e) => [e.className, e.textContent]));
    const at = (k: string) => parts.findIndex((p) => p[0] === k);
    expect(parts[at('mcard-addr')][1]).toBe(VENUE.get(c.id)!.address.split(',')[0]);
    expect(at('mcard-meta')).toBeLessThan(at('mcard-addr')); expect(at('mcard-addr')).toBeLessThan(at('mcard-train'));
  }
  if (isMobile) {
    await page.locator('#page-map .searchbar input').focus();
    await expect.poll(async () => (await box('#page-map .searchbar')).width, { message: 'typing gets the whole row' }).toBeGreaterThan(page.viewportSize()!.width - 40);
    await page.locator('#page-map .searchbar input').blur();
  }
  await page.evaluate((id) => (window as any).__tunedin.engine.o.onTapVenue(id), s.items[0].id);
  const style = (sel: string) => page.locator(sel).first().evaluate((e) => { const c = getComputedStyle(e); return [c.borderBottomWidth, c.borderBottomColor]; });
  await expect(page.locator('.dcard-head')).toBeVisible();
  expect(await style('.dcard-head')).toEqual(['2px', 'rgba(242, 145, 126, 0.55)']);
  for (const p of ['Search', 'Profile']) {
    await page.locator('nav.navbar').getByRole('button', { name: p, exact: true }).click();
    await page.waitForTimeout(400);
    await shot(page, info, `page-${p.toLowerCase()}`);
  }
});
