/**
 * axe scan (WCAG 2.1 A/AA) of every page and every open sheet / subpage / panel / popup: no serious or critical
 * violations. Readable text (>= 11 px) on each of them too.
 */
import AxeBuilder from '@axe-core/playwright';
import { test, expect, EVENTS, VENUE, useLocation, url, waitComposed, snapshot, smallText, shot } from './helpers';
import type { Page, TestInfo } from '@playwright/test';

const NOW = '2026-12-12T19:00';

async function scan(page: Page, info: TestInfo, name: string): Promise<void> {
  // let slide/fade-in animations finish (contrast measured mid-fade is not what users read)
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== 'running' || (a.effect?.getTiming().iterations ?? 1) === Infinity), null, { timeout: 5000 }).catch(() => {});
  const res = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze();
  const bad = res.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
  const lines = bad.map((v) => `${v.impact} ${v.id}: ${v.help} — ${v.nodes.slice(0, 3).map((n) => n.target.join(' ')).join(' | ')}`);
  const minor = res.violations.filter((v) => !bad.includes(v)).map((v) => `${v.impact} ${v.id}`);
  if (minor.length) info.annotations.push({ type: 'axe-minor', description: `${name}: ${minor.join(', ')}` });
  expect.soft(lines, `axe: ${name}`).toEqual([]);
  expect.soft(await smallText(page), `text >= 11 px: ${name}`).toEqual([]);
}

const nav = (page: Page, name: string) => page.locator('nav.navbar').getByRole('button', { name, exact: true }).click();

test('axe: map, dot sheet, search, filters, event sheet, profile, subpage, menu, panel, popup', async ({ page, context }, info) => {
  await useLocation(context, 'astor');
  await page.goto(url(NOW));
  await waitComposed(page);
  await scan(page, info, 'map');

  const s = await snapshot(page);
  await page.locator(`.mcard[data-id="${s.items[0].id}"]`).click();
  await expect(page.getByRole('dialog', { name: s.items[0].name })).toBeVisible();
  await page.waitForTimeout(500);
  // star one so the attended checkbox shows
  await page.getByRole('dialog', { name: s.items[0].name }).locator('button.star').first().click();
  const cal = page.getByRole('alertdialog', { name: 'Add this show to your calendar?' });
  await expect(cal).toBeVisible();
  await page.waitForTimeout(400);
  await scan(page, info, 'calendar popup');
  await cal.getByRole('button', { name: 'Yes', exact: true }).click();
  await scan(page, info, 'calendar choices');
  await shot(page, info, 'calendar-choices');
  await page.getByRole('alertdialog').getByRole('button', { name: /^(Cancel|Done)$/ }).click();
  await scan(page, info, 'map dot sheet');
  await shot(page, info, 'dot-sheet-starred');
  await page.goBack();

  await nav(page, 'Search');
  await expect(page.locator('#page-search .erow').nth(1)).toBeVisible();
  await scan(page, info, 'search');
  await shot(page, info, 'search');
  for (const i of [0, 2, 3]) {
    await page.locator('#page-search .filters .chip').nth(i).click();
    await expect(page.locator('#filter-editor')).toBeVisible();
    await scan(page, info, `search filter ${i}`);
    if (i === 2) await shot(page, info, 'search-date-filter');
    await page.locator('#page-search .filters .chip').nth(i).click();
  }
  await page.locator('#page-search .filters').getByRole('button', { name: 'Saved' }).click();
  await scan(page, info, 'search saved');
  await page.locator('#page-search .filters').getByRole('button', { name: 'Saved' }).click();
  await page.locator('#page-search .erow:not(.erow-head) .erow-open').first().click();
  await expect(page.locator('#page-search .sheet')).toBeVisible();
  await scan(page, info, 'search event sheet');
  await shot(page, info, 'search-event-sheet');
  await page.goBack();

  await nav(page, 'Profile');
  await scan(page, info, 'profile');
  await shot(page, info, 'profile');
  await page.locator('#sec-upcoming').getByRole('button').click();
  await expect(page.locator('#page-profile .subpage')).toBeVisible();
  await scan(page, info, 'profile subpage');
  await page.goBack();
  await page.getByRole('button', { name: /^Account menu/ }).click();
  await expect(page.locator('.menu-item').first()).toBeVisible();
  await scan(page, info, 'account menu');
  await page.locator('.menu-item', { hasText: 'Sign in' }).click();
  await page.waitForTimeout(400);
  await scan(page, info, 'account panel (sign in)');
  await shot(page, info, 'account-panels');
});

test('axe: "Did you go?" popup', async ({ page, context }, info) => {
  const e = EVENTS.find((x) => x.date === '2026-12-12' && x.startAt && x.startAt > '2026-12-12T20:00' && x.performers.length)!;
  await page.goto(url(NOW, '&p=search'));
  await page.getByRole('searchbox', { name: 'Search venues, performers and events' }).fill(e.performers[0]);
  await page.locator('#page-search').getByRole('button', { name: new RegExp(`at ${VENUE.get(e.v)!.name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}$`) }).first().click();
  const p2 = await context.newPage();
  await p2.goto(url('2026-12-13T10:00'));
  await expect(p2.getByRole('alertdialog')).toBeVisible();
  await p2.waitForTimeout(400);
  await scan(p2, info, 'did-you-go popup');
  await shot(p2, info, 'did-you-go');
});
