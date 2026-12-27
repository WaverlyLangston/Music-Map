/**
 * Load budget (spec / build prompt: first map on a mid phone over 4G in under ~3 s). Chrome DevTools throttling:
 * 9 Mbps down, 1.5 Mbps up, 150 ms RTT, CPU 4× slower. Measured from navigation start:
 *  - first map paint: basemap style + visible tiles loaded and drawn, and the coral you-dot on screen;
 *  - full composition: first composition layout done (routes, cards, signs) + the 320 ms fade-in.
 * Results go to the test annotations and e2e/results/load.json. Note: in CI WebGL is SwiftShader (software), which
 * is slower than a phone GPU, so these numbers are pessimistic.
 */
import { writeFileSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { test, expect, useLocation, url } from './helpers';

const OUT = join(dirname(fileURLToPath(import.meta.url)), 'results');
const NOW = '2026-12-12T19:00';

const PROBE = () => {
  const w = window as any;
  const tick = () => {
    const t = w.__tunedin;
    const m = t?.engine?.map;
    if (m && w.__firstMapPaint == null) {
      const you = document.querySelector('.you-dot') as HTMLElement | null;
      const r = you?.getBoundingClientRect();
      const youOn = !!r && r.width > 0 && r.top >= 0 && r.top < innerHeight;
      if (m.isStyleLoaded() && m.areTilesLoaded() && youOn) w.__firstMapPaint = performance.now();
    }
    if (w.__fullComposition == null && t?.engine?.firstLayoutAt != null) w.__fullComposition = t.engine.firstLayoutAt + 320;
    if (w.__firstMapPaint == null || w.__fullComposition == null) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
};

for (const mode of ['4G + 4x CPU', 'unthrottled'] as const) {
  test(`load budget (${mode})`, async ({ page, context }, info) => {
    test.skip(info.project.name !== 'phone-390', 'measured on the phone profile');
    await useLocation(context, 'astor');
    await page.addInitScript(PROBE);
    const cdp = await context.newCDPSession(page);
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled', { cacheDisabled: true });
    if (mode !== 'unthrottled') {
      await cdp.send('Network.emulateNetworkConditions', { offline: false, latency: 150, downloadThroughput: (9e6 / 8), uploadThroughput: (1.5e6 / 8) });
      await cdp.send('Emulation.setCPUThrottlingRate', { rate: 4 });
    }
    const bytes: Record<string, number> = {};
    const urls = new Map<string, string>();
    cdp.on('Network.responseReceived', (e: any) => urls.set(e.requestId, e.response.url));
    cdp.on('Network.loadingFinished', (e: any) => {
      const u = urls.get(e.requestId) ?? '';
      const k = /\.pmtiles/.test(u) ? 'tiles' : /graph\//.test(u) ? 'graph' : /transit\//.test(u) ? 'transit' : /data\/app\//.test(u) ? 'app-data' : /\.js/.test(u) ? 'js' : /\.woff2?/.test(u) ? 'fonts' : 'other';
      bytes[k] = (bytes[k] ?? 0) + e.encodedDataLength;
    });
    const near = process.env.E2E_NEAR ? `&near=${process.env.E2E_NEAR}` : '';
    await page.goto(url(NOW, near), { waitUntil: 'commit' });
    await page.waitForFunction(() => (window as any).__firstMapPaint != null, null, { timeout: 80_000, polling: 250 });
    const firstPaint = await page.evaluate(() => (window as any).__firstMapPaint as number);
    const bytesAtPaint = { ...bytes };
    const waterfall = await page.evaluate(() => performance.getEntriesByType('resource').map((r: any) => `${Math.round(r.startTime)}-${Math.round(r.responseEnd)} ${r.name.replace(/^.*\/Music-Map\//, '').slice(0, 60)}`));
    await page.waitForFunction(() => (window as any).__fullComposition != null, null, { timeout: 80_000, polling: 250 });
    const full = await page.evaluate(() => (window as any).__fullComposition as number);
    const maplibreFirstRender = await page.evaluate(() => (window as any).__tunedin.firstPaintAt() as number | null);
    await page.waitForFunction(() => (window as any).__appDataCompleteAt != null, null, { timeout: 80_000, polling: 100 });
    const dataAt = await page.evaluate(() => [(window as any).__appDataAt, (window as any).__appDataCompleteAt].map((x: number) => Math.round(x)));
    const kb = (o: Record<string, number>) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, Math.round(v / 1024)]));
    const result = { mode, near: process.env.E2E_NEAR ?? 'default', firstDataMs: dataAt[0], allDataMs: dataAt[1], date: new Date().toISOString(), firstMapPaintMs: Math.round(firstPaint), fullCompositionMs: Math.round(full), maplibreFirstRenderMs: maplibreFirstRender && Math.round(maplibreFirstRender), kbAtFirstPaint: kb(bytesAtPaint), kbTotal: kb(bytes), waterfall };
    info.annotations.push({ type: 'load', description: JSON.stringify(result) });
    mkdirSync(OUT, { recursive: true });
    writeFileSync(join(OUT, `load-${mode === 'unthrottled' ? 'unthrottled' : '4g'}.json`), JSON.stringify(result, null, 2));
    console.log('LOAD', JSON.stringify(result));
    if (mode !== 'unthrottled') expect.soft(firstPaint, 'first map paint under 3 s on 4G + 4x CPU').toBeLessThan(3000);
  });
}
