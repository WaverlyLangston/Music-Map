/**
 * The app data as signals, loaded once and shared by every page (map, search, profile, sheets).
 * `ensureAppData()` starts (or retries) the load; components read `appData.value` / `appDataError.value`.
 */
import { signal } from '@preact/signals';
import { loadAppData, type AppData, type AppEvent } from './load';
import { buildIndex } from '../logic/search';

export interface AppDataPlus extends AppData {
  eventById: Map<string, AppEvent>;
  /** Folded search text by event id. */
  index: Map<string, string>;
}

export const appData = signal<AppDataPlus | null>(null);
export const appDataError = signal(false);

let started = false;
export function ensureAppData(): void {
  if (started && !appDataError.value) return;
  started = true;
  appDataError.value = false;
  const put = (d: AppData) => {
    // timings for the load check (e2e/load.spec.ts): when the map first had data, and when every day was in
    const w = globalThis as unknown as { __appDataAt?: number; __appDataCompleteAt?: number };
    if (typeof performance !== 'undefined') {
      w.__appDataAt ??= performance.now();
      if (d.complete) w.__appDataCompleteAt ??= performance.now();
    }
    appData.value = { ...d, eventById: new Map(d.events.events.map((e) => [e.id, e])), index: buildIndex(d.search) };
  };
  loadAppData(put).then(put, () => {
    if (!appData.value) appDataError.value = true;
  });
}
