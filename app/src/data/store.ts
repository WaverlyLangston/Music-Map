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
  loadAppData().then(
    (d) => {
      appData.value = { ...d, eventById: new Map(d.events.events.map((e) => [e.id, e])), index: buildIndex(d.search) };
    },
    () => {
      appDataError.value = true;
    },
  );
}
