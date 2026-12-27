/** Load experiment (not part of the regular checks): how soon after opening does search find a far-off show?
 * Opens the map, goes to Search as soon as the map has data, types a performer whose only show is weeks away. */
import { test, expect, useLocation, url } from './helpers';

const NOW = '2026-12-12T19:00';
const WHO = process.env.E2E_WHO ?? 'Jon Bryant';

test('search finds a far-off show soon after load', async ({ page, context }, info) => {
  test.skip(info.project.name !== 'phone-390', 'phone profile');
  await useLocation(context, 'astor');
  const cdp = await context.newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
  await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: 9e6 / 8, uploadThroughput: 1.5e6 / 8 });
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
  const near = process.env.E2E_NEAR ? `&near=${process.env.E2E_NEAR}` : '';
  await page.goto(url(NOW, near), { waitUntil: 'commit' });
  await page.waitForFunction(() => (window as any).__appDataAt != null, null, { timeout: 60_000, polling: 50 });
  await page.locator('nav.navbar').getByRole('button', { name: 'Search', exact: true }).click();
  await page.getByRole('searchbox', { name: 'Search venues, performers and events' }).fill(WHO);
  const typedAt = await page.evaluate(() => performance.now());
  await expect(page.locator('#page-search .erows li').first()).toBeVisible({ timeout: 30_000 });
  const foundAt = await page.evaluate(() => performance.now());
  console.log('SEARCH', JSON.stringify({ near: process.env.E2E_NEAR ?? 'default', typedAt: Math.round(typedAt), foundAt: Math.round(foundAt), waitMs: Math.round(foundAt - typedAt) }));
});
