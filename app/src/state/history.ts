/**
 * Page navigation and the browser history (back button / back gesture).
 *
 * URL: the visible page is the `?p=` query parameter (`?p=search`, `?p=profile`; the map is the bare URL). Other
 * parameters (e.g. the test-only `?now=`) are kept. A query parameter needs no server-side SPA fallback, so it
 * works on GitHub Pages and from the Capacitor bundle's index.html.
 *
 * History rules:
 * - Switching tabs REPLACES the current entry (no history spam).
 * - Opening an overlay (sheet, subpage, side panel) PUSHES an entry; back closes the topmost overlay of the
 *   visible page. Closing an overlay from the UI calls history.back(), so the entry is consumed either way.
 * - Invariant: the number of overlay entries above the base entry (`state.d`) equals the number of open overlays
 *   on the visible page. Overlays stay open on a page you leave (per-session state); when you come back to it the
 *   entries are pushed again, and leaving a page with overlays steps history back so there are no dead entries.
 * - Back with no overlay open leaves the app (or goes to the previous site), as on any web page.
 */
import { session, setLayers, setPage, layersOf, type Layer, type PageId, PAGES, DEFAULT_PAGE } from './session';

interface HistState {
  tt: 1;
  d: number; // overlay entries above the base entry
}

function depth(): number {
  const s = history.state as HistState | null;
  return s && s.tt === 1 ? s.d : 0;
}

export function urlFor(p: PageId): string {
  // Keep other parameters exactly as written (e.g. ?now=2026-12-12T19:00 without %3A).
  const rest = location.search
    .replace(/^\?/, '')
    .split('&')
    .filter((kv) => kv && !kv.startsWith('p='));
  const parts = p === DEFAULT_PAGE ? rest : [`p=${p}`, ...rest];
  return location.pathname + (parts.length ? `?${parts.join('&')}` : '');
}

function replace(d: number): void {
  history.replaceState({ tt: 1, d } satisfies HistState, '', urlFor(session.value.page));
}

function push(d: number): void {
  history.pushState({ tt: 1, d } satisfies HistState, '', urlFor(session.value.page));
}

/** Steps of history.go() we triggered ourselves and whose popstate must not close overlays. */
let pendingSilentPops = 0;

function onPopState(): void {
  if (pendingSilentPops > 0) {
    pendingSilentPops--;
    replace(depth());
    return;
  }
  const page = session.value.page;
  const d = depth();
  const layers = layersOf(page);
  if (layers.length > d) setLayers(page, layers.slice(0, d));
  replace(Math.min(d, layersOf(page).length));
}

/** Call once at start-up: reads `?p=`, restores the session's page, aligns history with open overlays. */
export function initHistory(): void {
  const p = new URLSearchParams(location.search).get('p') as PageId | null;
  // On a fresh load the URL decides the page; on a reload it matches the session anyway.
  setPage(p && PAGES.includes(p) ? p : DEFAULT_PAGE);
  const want = layersOf(session.value.page).length;
  const d = depth();
  replace(Math.min(d, want));
  for (let i = d; i < want; i++) push(i + 1);
  window.addEventListener('popstate', onPopState);
}

/** Switch tabs. Replaces the history entry and re-aligns overlay entries with the target page. */
export function goTo(p: PageId): void {
  const from = session.value.page;
  if (from === p) return;
  const d = depth();
  setPage(p);
  const want = layersOf(p).length;
  if (want >= d) {
    replace(d);
    for (let i = d; i < want; i++) push(i + 1);
  } else {
    // Drop surplus entries left by the previous page's overlays (they stay open in that page's state).
    pendingSilentPops++;
    history.go(want - d);
  }
}

/** Open an overlay on a page (default: the visible page) and push a history entry for it. */
export function openLayer(layer: Layer, page: PageId = session.value.page): void {
  const layers = layersOf(page);
  const top = layers[layers.length - 1];
  if (top && top.kind === layer.kind && top.id === layer.id) return;
  // A new sheet replaces an open sheet on top (tapping another dot), without another entry.
  if (top && top.kind === 'sheet' && layer.kind === 'sheet') {
    setLayers(page, [...layers.slice(0, -1), layer]);
    return;
  }
  setLayers(page, [...layers, layer]);
  if (page === session.value.page) push(depth() + 1);
}

/** Close the topmost overlay of the visible page (UI close button, drag down, ESC). */
export function closeLayer(page: PageId = session.value.page): void {
  const layers = layersOf(page);
  if (!layers.length) return;
  if (page === session.value.page && depth() > 0) {
    history.back(); // popstate closes it, keeping history and state in step
  } else {
    setLayers(page, layers.slice(0, -1));
  }
}

/** Update the top overlay in place (e.g. sheet dragged to full height) without touching history. */
export function patchTopLayer(patch: Partial<Layer>, page: PageId = session.value.page): void {
  const layers = layersOf(page);
  if (!layers.length) return;
  setLayers(page, [...layers.slice(0, -1), { ...layers[layers.length - 1], ...patch }]);
}
