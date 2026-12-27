import { defineConfig } from 'vitest/config';
import preact from '@preact/preset-vite';
import { VitePWA } from 'vite-plugin-pwa';
import { readFileSync, existsSync } from 'node:fs';
import type { Plugin } from 'vite';
import { buildEntry, icsPath, inputFromAppEvent, toICS } from './src/logic/calendar';
import type { AppFile } from './src/data/load';

/** One .ics per event in app.json (data/ics/<id>.ics) for "Add to calendar" on iPhones (src/logic/calendar.ts). */
function icsFiles(): Plugin {
  return {
    name: 'ics-files',
    apply: 'build',
    generateBundle() {
      const src = new URL('./public/data/app/app.json', import.meta.url);
      if (!existsSync(src)) return;
      const f = JSON.parse(readFileSync(src, 'utf8')) as AppFile;
      const venues = new Map(f.venues.map((v) => [v.id, v]));
      const stamp = new Date(f.generated_at || Date.now());
      for (const e of f.events) {
        const ics = toICS(buildEntry(inputFromAppEvent(e, venues.get(e.v))), e.id, isNaN(+stamp) ? new Date() : stamp);
        this.emitFile({ type: 'asset', fileName: icsPath(e.id), source: ics });
      }
    },
  };
}

// BASE_PATH: '/Music-Map/' for GitHub Pages (default), './' for the Capacitor wrap.
// All runtime URLs are built from import.meta.env.BASE_URL, so the same code serves both.
const base = process.env.BASE_PATH ?? '/Music-Map/';

export default defineConfig({
  base,
  plugins: [
    preact(),
    icsFiles(),
    VitePWA({
      registerType: 'autoUpdate',
      injectRegister: 'auto',
      includeAssets: ['icons/*.png', 'favicon.svg'],
      manifest: {
        name: 'Tuned In',
        short_name: 'Tuned In',
        description: 'Live music near you in New York City, tonight and this month.',
        lang: 'en-US',
        start_url: '.',
        scope: '.',
        display: 'standalone',
        orientation: 'portrait',
        theme_color: '#1C1824',
        background_color: '#1C1824',
        icons: [
          { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: 'icons/icon-maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        // Precache only the app shell (JS, CSS, HTML, fonts, icons). The big map assets under
        // data/tiles, data/graph and data/transit are never precached.
        globPatterns: ['**/*.{js,css,html,svg,png,woff2}'],
        globIgnores: ['data/**', '**/*-cyrillic-*', '**/*-greek-*', '**/*-vietnamese-*'],
        maximumFileSizeToCacheInBytes: 4 * 1024 * 1024,
        navigateFallback: 'index.html',
        navigateFallbackDenylist: [/\/data\//],
        runtimeCaching: [
          {
            // Small app data (events, venues, performers, search): fresh when online, cached for offline.
            urlPattern: ({ url }) => /\/data\/app\/(?:days\/)?[^/]+\.json$/.test(url.pathname),
            handler: 'NetworkFirst',
            options: { cacheName: 'app-data', networkTimeoutSeconds: 4, expiration: { maxEntries: 150 } },
          },
          {
            // PMTiles is read with HTTP range requests; a CacheFirst SW cache would store/serve 206 partials
            // unreliably, so tiles go straight to the network (the browser HTTP cache still applies).
            urlPattern: ({ url }) => url.pathname.endsWith('.pmtiles'),
            handler: 'NetworkOnly',
          },
          {
            // Walking graph and subway data are fetched whole (no range requests): cache after first use.
            urlPattern: ({ url }) => /\/data\/(graph|transit)\//.test(url.pathname),
            handler: 'CacheFirst',
            options: {
              cacheName: 'map-assets',
              expiration: { maxEntries: 10, maxAgeSeconds: 7 * 24 * 3600 },
              cacheableResponse: { statuses: [200] },
            },
          },
        ],
      },
    }),
  ],
  build: {
    target: 'es2020',
    chunkSizeWarningLimit: 1500,
  },
  test: {
    environment: 'node',
    include: ['src/**/*.test.ts'],
  },
});
