/**
 * `?details=card` (src/state/details.ts): tapping a venue opens one docked card at the bottom centre instead of the
 * dot sheet; the route (origin, destination, walking line, tube) is framed in the space above the card. Screenshots
 * of the composition with the shallower tubes, the docked card for a venue reached by train if there is one, and
 * for the farthest walk.
 */
import { test, expect, useLocation, url, waitComposed, settle, snapshot, toPage, tapAt, shot, VENUE, type Snapshot } from './helpers';

const NOW = '2026-12-12T19:00';

test.beforeEach(async ({ context, page }) => {
  await useLocation(context, 'astor');
  await page.goto(url(NOW, '&details=card'));
  await waitComposed(page);
});

async function openCard(page: import('@playwright/test').Page, s: Snapshot, id: string, touch: boolean) {
  const it = s.items.find((i) => i.id === id)!;
  await tapAt(page, await toPage(page, it.at), touch);
  const card = page.locator('#page-map .dcard');
  await expect(card, 'docked card opens').toBeVisible();
  await expect(card.getByRole('heading', { name: VENUE.get(id)!.name })).toBeVisible();
  await page.waitForFunction(([id, seq]) => {
    const t = (window as any).__tunedin;
    const x = t.snapshot();
    return x.layoutSeq > seq && x.items.length === 1 && x.items[0].id === id && x.cards.length === 0 && !t.engine.map.isMoving();
  }, [id, s.layoutSeq] as const, { timeout: 30_000 });
  await settle(page);
  return card;
}

test('details=card: no sheet, one docked card, route centred above it', async ({ page, isMobile }, info) => {
  const s = await snapshot(page);
  await shot(page, info, 'card-mode-composition');
  const byTrain = s.items.find((i) => i.train && !i.here);
  const farthest = [...s.items].filter((i) => !i.here).sort((a, b) => (b.walkMin ?? 0) - (a.walkMin ?? 0))[0];
  const picks = [...new Set([byTrain?.id, farthest?.id].filter(Boolean) as string[])];
  expect(picks.length, 'a venue to tap').toBeGreaterThan(0);
  for (const [k, id] of picks.entries()) {
    const before = k === 0 ? s : await snapshot(page);
    if (k > 0) {
      await page.locator('#page-map .dcard').getByRole('button', { name: 'Close' }).click();
      await expect(page.locator('#page-map .dcard')).toBeHidden();
      await waitComposed(page, before.layoutSeq);
    }
    const s0 = await snapshot(page);
    const card = await openCard(page, s0, id, isMobile);
    await expect(page.locator('#page-map .sheet'), 'no dot sheet').toHaveCount(0);
    const t = await snapshot(page);
    const mb = (await page.locator('#page-map .map-root').boundingBox())!;
    const cb = (await card.boundingBox())!;
    const cardTop = cb.y - mb.y;
    expect.soft(cb.height, 'card at most 40% of the map height').toBeLessThanOrEqual(t.H * 0.4 + 1);
    expect.soft(Math.abs(cb.x - mb.x + cb.width / 2 - t.W / 2), 'card centred').toBeLessThan(2);
    const sb = (await page.locator('.map-search-wrap .searchbar').boundingBox())!;
    const top = sb.y + sb.height - mb.y;
    const inFree = (p: [number, number]) => p[0] >= 0 && p[0] <= t.W && p[1] >= top && p[1] <= cardTop;
    expect.soft(t.origin && inFree(t.origin), 'origin between the search bar and the card').toBe(true);
    expect.soft(inFree(t.items[0].at), 'destination between the search bar and the card').toBe(true);
    const line = t.routes[0]?.line ?? [];
    expect.soft(line.filter((p) => !inFree(p)).length, 'walking route above the card').toBe(0);
    for (const tube of t.tubes) expect.soft(tube.pipe.filter((p) => p[1] > cardTop).length, `${tube.ref} tube above the card`).toBe(0);
    // the route reads big: its on-screen extent fills a good part of the free area
    const pts = [t.origin!, t.items[0].at, ...line];
    const w = Math.max(...pts.map((p) => p[0])) - Math.min(...pts.map((p) => p[0]));
    const h = Math.max(...pts.map((p) => p[1])) - Math.min(...pts.map((p) => p[1]));
    // centred left to right: the drawn route (walk, tube) leaves about the same margin on both sides
    const drawn = [...pts, ...t.tubes.flatMap((tb) => tb.pipe)];
    const dl = Math.min(...drawn.map((p) => p[0])), dr = t.W - Math.max(...drawn.map((p) => p[0]));
    expect.soft(Math.abs(dl - dr), `route centred left to right (margins ${Math.round(dl)} and ${Math.round(dr)} px)`).toBeLessThan(Math.max(40, t.W * 0.15));
    info.annotations.push({ type: 'route extent', description: `${VENUE.get(id)!.name}: ${Math.round(w)}×${Math.round(h)} px in ${t.W}×${Math.round(cardTop - top)} free; zoom ${t.camera.zoom.toFixed(2)}; train ${t.items[0].train?.ref ?? 'none'}` });
    await shot(page, info, k === 0 && byTrain ? 'card-details-train' : 'card-details-walk');
  }
  // Escape (focus is on the card) closes it
  await page.locator('#page-map .dcard').focus();
  await page.keyboard.press('Escape');
  await expect(page.locator('#page-map .dcard')).toBeHidden();
});
