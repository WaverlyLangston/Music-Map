/**
 * Page state, saves and history: state survives tab switches and reloads and resets in a new session; star → Saved
 * filter → profile Upcoming; "attended?" enabled only once started; "Did you go?" once on the next day; the back
 * button closes sheets, subpages and panels.
 */
import { test, expect, EVENTS, VENUE, useLocation, url, waitComposed, snapshot, ctxOptions, toPage, tapAt, guardPage, mockGeoSearch, type Ev } from './helpers';
import type { Page } from '@playwright/test';

const NOW = '2026-12-12T19:00';
const nav = (page: Page, name: 'Map' | 'Search' | 'Profile') => page.locator('nav.navbar').getByRole('button', { name, exact: true }).click();
const saves = (page: Page) => page.evaluate(() => JSON.parse(localStorage.getItem('tunedin.saves.v1') || '{}').rows ?? {});

/** Star an event from the search page (search by its first performer, then its row's star). Returns the id that was
 *  actually saved: with more data a performer can have several shows at the venue, so the tests follow the saved row
 *  rather than assume which one the first star belongs to (2026-12-27). */
async function starFromSearch(page: Page, e: Ev): Promise<string> {
  const before = new Set(Object.keys(await saves(page)));
  await nav(page, 'Search');
  const input = page.getByRole('searchbox', { name: 'Search venues, performers and events' });
  await input.fill(e.performers[0]);
  const venue = VENUE.get(e.v)!.name;
  const star = page.locator('#page-search').getByRole('button', { name: new RegExp(`^Save .* at ${venue.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}$`) }).first();
  await expect(star).toBeVisible();
  await star.click();
  await expect(star).toHaveAttribute('aria-pressed', 'true');
  // starring asks about the calendar; No closes it
  const cal = page.getByRole('alertdialog', { name: 'Add this show to your calendar?' });
  await expect(cal).toBeVisible();
  await cal.getByRole('button', { name: 'No', exact: true }).click();
  await expect(cal).toBeHidden();
  await input.fill('');
  const added = Object.keys(await saves(page)).filter((k) => !before.has(k));
  expect(added.length, 'one show saved').toBe(1);
  return added[0];
}

const timedTonight = EVENTS.find((e) => e.date === '2026-12-12' && e.startAt && e.startAt >= '2026-12-12T21:00' && e.startAt < '2026-12-12T23:00' && e.performers.length)!;
const untimedTomorrow = EVENTS.find((e) => e.date === '2026-12-13' && !e.startAt && e.performers.length)!;
const timedTonight2 = EVENTS.find((e) => e !== timedTonight && e.date === '2026-12-12' && e.startAt && e.startAt > '2026-12-12T20:00' && e.performers.length && e.v !== timedTonight.v)!;

test.describe('state', () => {
  test.beforeEach(async ({ context }) => { await useLocation(context, 'astor'); });

  test('page state survives tab switches and reload, resets in a new session', async ({ page, browser }, info) => {
    await page.goto(url(NOW));
    await waitComposed(page);
    const cam = (await snapshot(page)).camera;
    await nav(page, 'Search');
    const input = page.getByRole('searchbox', { name: 'Search venues, performers and events' });
    await input.fill('trio');
    await page.locator('#page-search .filters').locator('.chip').nth(2).click();
    await expect(page.locator('#filter-editor')).toBeVisible();
    await page.locator('#page-search .filters').locator('.chip').nth(2).click(); // close it again
    await page.locator('#page-search').evaluate((el) => { el.scrollTop = 500; el.dispatchEvent(new Event('scroll')); });
    await page.waitForTimeout(300);
    const scrolled = await page.locator('#page-search').evaluate((el) => el.scrollTop);
    await nav(page, 'Profile');
    await nav(page, 'Search');
    await expect(input).toHaveValue('trio');
    expect(Math.abs((await page.locator('#page-search').evaluate((el) => el.scrollTop)) - scrolled), 'scroll kept on tab switch').toBeLessThan(4);
    await page.waitForTimeout(600); // session store is debounced
    await page.reload();
    await expect(page.locator('#page-search')).toBeVisible();
    await expect(input).toHaveValue('trio');
    await expect.poll(() => page.locator('#page-search').evaluate((el) => el.scrollTop), { message: 'scroll restored after reload' }).toBeGreaterThan(scrolled - 4);
    await nav(page, 'Map');
    await page.waitForFunction(() => (window as any).__tunedin?.snapshot().layoutSeq > 0, null, { timeout: 60_000 });
    const cam2 = (await snapshot(page)).camera;
    expect(Math.abs(cam2.zoom - cam.zoom), 'map camera kept after reload').toBeLessThan(0.02);

    // new session: defaults
    const ctx = await browser.newContext(ctxOptions(info));
    await mockGeoSearch(ctx);
    const p2 = await ctx.newPage();
    const problems: string[] = [];
    guardPage(p2, problems);
    await p2.goto(url(NOW, '&p=search'));
    await expect(p2.getByRole('searchbox', { name: 'Search venues, performers and events' })).toHaveValue('');
    expect(await p2.locator('#page-search').evaluate((el) => el.scrollTop)).toBe(0);
    await ctx.close();
    expect(problems).toEqual([]);
  });

  test('star → Saved filter → profile Upcoming', async ({ page }) => {
    await page.goto(url(NOW, '&p=search'));
    const savedId = await starFromSearch(page, timedTonight);
    const chip = page.locator('#page-search .filters').getByRole('button', { name: 'Saved' });
    await chip.click();
    await expect(chip).toHaveAttribute('aria-pressed', 'true');
    const rows = page.locator('#page-search ol.erows > li.erow');
    await expect(rows).toHaveCount(1);
    await expect(rows.first()).toContainText(VENUE.get(timedTonight.v)!.name);
    await chip.click();
    await nav(page, 'Profile');
    const upcoming = page.locator('#page-profile section[aria-labelledby="sec-upcoming"]');
    await expect(upcoming).toContainText(VENUE.get(timedTonight.v)!.name);
    expect(Object.keys(await saves(page))).toEqual([savedId]);
  });

  test('"attended?" is disabled before the start and enabled after (untimed: from its date)', async ({ page }) => {
    await page.goto(url(NOW, '&p=search'));
    const untimedId = await starFromSearch(page, untimedTomorrow);
    await nav(page, 'Profile');
    const venue = VENUE.get(untimedTomorrow.v)!.name;
    await page.locator('#page-profile section[aria-labelledby="sec-upcoming"]').getByRole('button', { name: venue, exact: true }).first().click();
    const sheet = page.getByRole('dialog', { name: new RegExp(`at ${venue}`) });
    const box = sheet.getByRole('checkbox', { name: /attended/ });
    await expect(box).toBeDisabled();
    // the next day (its listing date): enabled; tick it → Recent shows
    await page.goto(url('2026-12-13T12:00', '&p=profile'));
    const sheet2 = page.getByRole('dialog', { name: new RegExp(`at ${venue}`) });
    if (!(await sheet2.isVisible())) await page.locator('#page-profile section[aria-labelledby="sec-upcoming"]').getByRole('button', { name: venue, exact: true }).first().click();
    const box2 = sheet2.getByRole('checkbox', { name: /attended/ });
    await expect(box2).toBeEnabled();
    await box2.check();
    expect((await saves(page))[untimedId].attended).toBe(true);
    await page.goBack();
    await expect(page.locator('#page-profile section[aria-labelledby="sec-history"]')).toContainText(venue);
  });

  test('known gap: a started timed show can be marked attended the same night', async ({ page }) => {
    test.fail(true, 'Spec gap: once a timed show starts it leaves Upcoming, search and the map, so "attended?" is only reachable through "Did you go?" the next morning.');
    await page.goto(url(NOW, '&p=search'));
    await starFromSearch(page, timedTonight);
    const later = `${timedTonight.startAt!.slice(0, 11)}${String(Number(timedTonight.startAt!.slice(11, 13)) + 1).padStart(2, '0')}:00`;
    await page.goto(url(later, '&p=profile'));
    await expect(page.locator('#page-profile').getByRole('button', { name: VENUE.get(timedTonight.v)!.name, exact: true })).toBeVisible({ timeout: 5000 });
  });

  test('"Did you go?" once on the next day; Yes recorded; "Ask me later" re-asks on a later day', async ({ page, context }) => {
    await page.goto(url(NOW, '&p=search'));
    const id1 = await starFromSearch(page, timedTonight);
    const id2 = await starFromSearch(page, timedTonight2);
    await page.close();

    // before 06:00 the night is not over: no prompt
    const early = await context.newPage();
    await early.goto(url('2026-12-13T05:00'));
    await early.waitForTimeout(1500);
    await expect(early.getByRole('alertdialog')).toHaveCount(0);
    await early.close();

    const p = await context.newPage();
    await p.goto(url('2026-12-13T10:00'));
    const dlg = p.getByRole('alertdialog');
    await expect(dlg).toBeVisible();
    const first = (await dlg.textContent())!;
    const firstEv = first.includes(VENUE.get(timedTonight.v)!.name) ? timedTonight : timedTonight2;
    const otherEv = firstEv === timedTonight ? timedTonight2 : timedTonight;
    await expect(dlg).toContainText(/Did you go to .* at /);
    await dlg.getByRole('button', { name: 'Yes' }).click();
    await expect(dlg).toContainText(VENUE.get(otherEv.v)!.name);
    await dlg.getByRole('button', { name: 'Ask me later' }).click();
    await expect(p.getByRole('alertdialog')).toHaveCount(0);
    const rows = await saves(p);
    const firstId = firstEv === timedTonight ? id1 : id2;
    const otherId = firstEv === timedTonight ? id2 : id1;
    expect(rows[firstId].attended).toBe(true);
    expect(rows[otherId].attended ?? null).toBe(null);
    // reload and a new tab the same day: not asked again
    await p.reload();
    await p.waitForTimeout(1500);
    await expect(p.getByRole('alertdialog')).toHaveCount(0);
    await p.close();
    const same = await context.newPage();
    await same.goto(url('2026-12-13T18:00'));
    await same.waitForTimeout(1500);
    await expect(same.getByRole('alertdialog')).toHaveCount(0);
    await same.close();
    // a later day: only the "later" one is asked
    const next = await context.newPage();
    await next.goto(url('2026-12-14T10:00'));
    const d2 = next.getByRole('alertdialog');
    await expect(d2).toBeVisible();
    await expect(d2).toContainText(VENUE.get(otherEv.v)!.name);
    await d2.getByRole('button', { name: 'No' }).click();
    await expect(next.getByRole('alertdialog')).toHaveCount(0);
    expect((await saves(next))[otherId].attended).toBe(false);
    await next.goto(url('2026-12-15T10:00'));
    await next.waitForTimeout(1500);
    await expect(next.getByRole('alertdialog')).toHaveCount(0);
  });
});

test.describe('back button', () => {
  test.beforeEach(async ({ context }) => { await useLocation(context, 'astor'); });

  test('closes the dot sheet on the map', async ({ page, isMobile }) => {
    await page.goto(url(NOW));
    await waitComposed(page);
    const s = await snapshot(page);
    const d = s.dots.find((x) => x.comp)!;
    const card = page.locator(`.mcard[data-id="${d.id}"]`);
    await card.click();
    const sheet = page.getByRole('dialog', { name: VENUE.get(d.id)!.name });
    await expect(sheet).toBeVisible();
    await page.goBack();
    await expect(sheet).toBeHidden();
    await expect(page.locator('#page-map')).toBeVisible();
    // tapping the dot itself works too (the camera may have moved: project it again)
    await waitComposed(page, (await snapshot(page)).layoutSeq - 1);
    const d2 = (await snapshot(page)).dots.find((x) => x.id === d.id)!;
    await tapAt(page, await toPage(page, d2.at), isMobile);
    await expect(sheet).toBeVisible();
    await page.goBack();
    await expect(sheet).toBeHidden();
  });

  test('closes the search event sheet, the profile subpage and the account panels', async ({ page }) => {
    await page.goto(url(NOW));
    await nav(page, 'Search');
    await page.locator('#page-search .erow:not(.erow-head) .erow-open').first().click();
    const sheet = page.locator('#page-search .sheet');
    await expect(sheet).toBeVisible();
    await page.goBack();
    await expect(sheet).toBeHidden();
    await expect(page.locator('#page-search')).toBeVisible();

    await nav(page, 'Profile');
    await page.locator('#sec-upcoming').getByRole('button').click();
    const sub = page.locator('#page-profile .subpage');
    await expect(sub).toBeVisible();
    await page.goBack();
    await expect(sub).toBeHidden();

    await page.getByRole('button', { name: /^Account menu/ }).click();
    const menu = page.getByRole('dialog', { name: /account/i }).first();
    await expect(menu).toBeVisible();
    await page.locator('.menu-item', { hasText: 'App settings' }).click();
    await expect(page.getByRole('dialog', { name: 'App settings' })).toBeVisible();
    await page.goBack();
    await expect(page.getByRole('dialog', { name: 'App settings' })).toBeHidden();
    await expect(page.locator('.menu-item', { hasText: 'App settings' })).toBeVisible();
    await page.goBack();
    await expect(page.locator('.menu-item', { hasText: 'App settings' })).toBeHidden();
    await expect(page.locator('#page-profile')).toBeVisible();
  });
});
