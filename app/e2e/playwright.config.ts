/**
 * Playwright checks for the web app (docs/app/checks.md). Runs against `vite preview` of a production build
 * (map assets from the app-assets branch in public/data/). WebGL runs on SwiftShader so headless CI can draw the map.
 *
 *   cd app && npm run build && npm run e2e            (E2E_BASE_URL=… to test another server, e.g. the live site)
 *   npm run e2e:load                                   (load budget alone, one worker: the numbers that count)
 */
import { defineConfig } from '@playwright/test';

const PORT = Number(process.env.E2E_PORT ?? 4173);
const BASE = process.env.E2E_BASE_URL ?? `http://localhost:${PORT}/Music-Map/`;
const GL_ARGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];

const phone = (width: number, height: number) => ({
  viewport: { width, height },
  deviceScaleFactor: 2,
  isMobile: true,
  hasTouch: true,
  userAgent:
    'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36',
});

export default defineConfig({
  testDir: '.',
  testMatch: '*.spec.ts',
  outputDir: './results/artifacts',
  timeout: 90_000,
  expect: { timeout: 20_000 },
  fullyParallel: true,
  workers: Number(process.env.E2E_WORKERS ?? 2),
  retries: 0,
  reporter: [['list'], ['json', { outputFile: `./results/${process.env.E2E_RESULTS ?? 'results'}.json` }]],
  use: {
    baseURL: BASE,
    timezoneId: 'America/New_York',
    locale: 'en-US',
    serviceWorkers: 'block',
    launchOptions: { args: GL_ARGS },
    trace: 'off',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'phone-390', use: phone(390, 844) },
    { name: 'phone-360', use: phone(360, 780) },
    { name: 'desktop-1440', use: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 } },
  ],
  webServer: process.env.E2E_BASE_URL
    ? undefined
    : {
        command: `npx vite preview --port ${PORT} --strictPort --bypass-lock`,
        cwd: '..',
        url: BASE,
        reuseExistingServer: true,
        timeout: 60_000,
      },
});
