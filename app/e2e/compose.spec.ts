/**
 * First-load composition on December evenings × locations × viewports: today rule, zoom rule, fallback origin, card
 * text, card overlaps (cards, dots, routes; soft: stubs, tubes, signs), readable text, screenshots.
 */
import { test, expect, ctxOptions, NIGHTS, ASTOR, VENUE, todayIds, expectedZoomIds, metersBetween, useLocation, url, waitComposed, snapshot, view, cardOverlaps, chromeRects, rectsIntersect, smallText, shot, type Loc } from './helpers';

const LOCS: Loc[] = ['astor', 'denied', 'boston'];

for (const now of NIGHTS) {
  for (const loc of LOCS) {
    test(`first load ${now} ${loc}`, async ({ page, context }, info) => {
      // every location on the main phone size; the other sizes get Astor on every night and the others on one
      test.skip(info.project.name !== 'phone-390' && loc !== 'astor' && now !== '2026-12-12T19:00', 'matrix trimmed on secondary viewports');
      await useLocation(context, loc);
      await page.goto(url(now));
      await waitComposed(page);
      const v = (await view(page))!;
      expect(v, 'debug hook view()').toBeTruthy();
      const s = await snapshot(page);
      await shot(page, info, `map-${now.replace(/[:]/g, '')}-${loc}`);

      // today rule (independent re-implementation over events.json)
      const want = todayIds(now);
      expect.soft(new Set(v.todayEvents), 'today = not-started events of today + before 6 am tomorrow; untimed for their date').toEqual(want);

      // origin
      if (loc === 'astor') {
        expect.soft(metersBetween(v.origin, [ASTOR.longitude, ASTOR.latitude]), 'origin = user location').toBeLessThan(5);
      } else if (v.todayVenues >= 3) {
        // fallback: a cluster head with 3+ venues within 700 m, centroid + ≤ 140 m jitter, snapped to a street
        const within = v.all.filter(([id]) => metersBetween(v.origin, [VENUE.get(id)!.lon, VENUE.get(id)!.lat]) < 1000).length;
        expect.soft(within, 'fallback origin near a cluster of venues with shows today').toBeGreaterThanOrEqual(Math.min(3, v.todayVenues));
        expect.soft(metersBetween(v.origin, [ASTOR.longitude, ASTOR.latitude]) > 1 || loc === 'astor', 'not the Astor fix').toBe(true);
      }
      const you = page.locator('.you-dot');
      await expect.soft(you, 'coral you-dot').toBeVisible();

      if (v.todayVenues === 0) {
        await expect(page.locator('.map-quiet')).toContainText('no shows');
        return;
      }

      // zoom rule on the page's own walking distances
      expect.soft(new Set(v.ids), 'zoom rule: nearest 3 (past 2.4 km if needed)').toEqual(new Set(expectedZoomIds(v.all)));
      expect.soft(v.ids.length).toBeLessThanOrEqual(3);
      expect.soft(v.ids.length).toBeGreaterThanOrEqual(Math.min(3, v.todayVenues));
      expect.soft(s.items.map((i) => i.id).sort(), 'cards = chosen venues').toEqual([...v.ids].sort());

      // every chosen venue, its card and the origin on screen, clear of the chrome
      const chrome = await chromeRects(page);
      for (const it of s.items) {
        expect.soft(it.at[0] >= 0 && it.at[0] <= s.W && it.at[1] >= 0 && it.at[1] <= s.H, `${it.name} dot on screen`).toBe(true);
      }
      for (const c of s.cards) for (const r of chrome) expect.soft(rectsIntersect(c, r), `card ${c.id} clear of the chrome`).toBe(false);

      // card text: name, ≤ 2 acts, "8:00 PM | 4 min walk", "or (6) 9 min"
      for (const card of await page.locator('.mcard[data-id]').all()) {
        const meta = (await card.locator('.mcard-meta').textContent())!;
        expect.soft(meta, 'card meta').toMatch(/^(\d{1,2}:\d{2} (AM|PM)|time not listed)( \| (\d+ min walk|here))?$/);
        const acts = card.locator('.mcard-acts');
        if (await acts.count()) {
          const id = await card.getAttribute('data-id');
          const it = s.items.find((i) => i.id === id)!;
          expect.soft(it.acts.split(', ').length, 'at most two acts').toBeLessThanOrEqual(2);
        }
        const train = card.locator('.mcard-train');
        if (await train.count()) expect.soft((await train.textContent())!.replace(/\s+/g, ' ').trim(), 'train line').toMatch(/^or \S+(?:→\S+)* \d+ min$/);
        const ff = await card.locator('.mcard-name').evaluate((e) => getComputedStyle(e).fontFamily);
        expect.soft(ff, 'venue name in Instrument Serif').toMatch(/Instrument Serif/);
      }

      // overlaps
      const ov = cardOverlaps(s);
      expect.soft(ov.hard, 'cards must not overlap cards, dots, the you-dot or routes').toEqual([]);
      // soft rules (brief: cards avoid stubs, tubes, signs and other venues' dots) are reported, not failed
      if (ov.soft.length) info.annotations.push({ type: 'soft-overlap', description: ov.soft.join('; ') });

      // readable text on the map page
      expect.soft(await smallText(page, '#page-map'), 'map text >= 11 px').toEqual([]);
    });
  }
}

test('fallback point is random per session and kept across reloads', async ({ browser }, info) => {
  test.skip(info.project.name !== 'phone-390', 'once');
  const origins: [number, number][] = [];
  for (let i = 0; i < 3; i++) {
    const ctx = await browser.newContext(ctxOptions(info));
    const p = await ctx.newPage();
    await p.goto(url('2026-12-12T19:00'));
    await waitComposed(p);
    const v1 = (await view(p))!;
    origins.push(v1.origin);
    if (i === 0) {
      await p.reload();
      await waitComposed(p);
      const v2 = (await view(p))!;
      expect(metersBetween(v1.origin, v2.origin), 'same origin after reload').toBeLessThan(1);
    }
    await ctx.close();
  }
  const distinct = new Set(origins.map((o) => o.map((x) => x.toFixed(5)).join())).size;
  expect(distinct, 'new sessions pick new random points').toBeGreaterThan(1);
});
