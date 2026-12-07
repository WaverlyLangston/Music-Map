/**
 * NYC GeoSearch (NYC Planning Labs; free, no key): address suggestions and lookup for the map's search bar.
 * Only the text the user typed is sent. Results outside the five boroughs are dropped.
 */
import { inNYC, type LonLat } from '../logic/geo';

export const GEOSEARCH = 'https://geosearch.planninglabs.nyc/v2';

export interface Place {
  label: string;
  lon: number;
  lat: number;
}

interface Feature {
  geometry?: { coordinates?: [number, number] };
  properties?: { label?: string; name?: string; borough?: string };
}

function toPlaces(json: unknown): Place[] {
  const feats = ((json as { features?: Feature[] })?.features ?? []) as Feature[];
  const out: Place[] = [];
  for (const f of feats) {
    const c = f.geometry?.coordinates;
    if (!c || c.length < 2) continue;
    const p: LonLat = [Number(c[0]), Number(c[1])];
    if (!Number.isFinite(p[0]) || !Number.isFinite(p[1]) || !inNYC(p)) continue;
    const label = (f.properties?.label ?? f.properties?.name ?? '').replace(/, USA$/, '');
    if (!label || out.some((o) => o.label === label)) continue;
    out.push({ label, lon: p[0], lat: p[1] });
  }
  return out;
}

async function get(path: string, text: string, signal?: AbortSignal): Promise<Place[]> {
  const res = await fetch(`${GEOSEARCH}/${path}?text=${encodeURIComponent(text)}`, { signal });
  if (!res.ok) throw new Error(`geosearch ${res.status}`);
  return toPlaces(await res.json());
}

/** Address suggestions while typing. */
export function autocomplete(text: string, signal?: AbortSignal): Promise<Place[]> {
  return get('autocomplete', text, signal);
}

/** Best match for submitted text (null when nothing in NYC matches). */
export async function lookup(text: string, signal?: AbortSignal): Promise<Place | null> {
  const r = await get('search', text, signal);
  return r[0] ?? null;
}
