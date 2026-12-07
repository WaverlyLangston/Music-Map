/**
 * Profile lists (pure): upcoming saves, attended history, performers seen. All work from the saved snapshots, so
 * history survives events leaving the dataset.
 */
import { fold } from './search';
import { compareByStart, hasStarted, isFuture, nightOf, startSortKey } from './time';
import type { SaveRow, SaveRows } from '../state/saves';

/** Starred future events, soonest first. */
export function upcomingRows(rows: SaveRows, at: Date): SaveRow[] {
  return Object.values(rows)
    .filter((r) => r.starred_at && isFuture(r.snapshot, at))
    .sort((a, b) => compareByStart(a.snapshot, b.snapshot));
}

/** Attended events that have started, most recent first. */
export function attendedRows(rows: SaveRows, at: Date): SaveRow[] {
  return Object.values(rows)
    .filter((r) => r.attended === true && hasStarted(r.snapshot, at))
    .sort((a, b) => -compareByStart(a.snapshot, b.snapshot));
}

export interface PerformerSeen {
  key: string;
  name: string;
  pid: string | null;
  times: number;
  last: string; // night date of the most recent attended show
  lastKey: string; // sort key
}

/** Performers from attended events: trusted id when known, else the name as listed (folded for matching). */
export function performersSeen(attended: SaveRow[]): PerformerSeen[] {
  const m = new Map<string, PerformerSeen>();
  for (const r of attended) {
    const s = r.snapshot;
    const k = startSortKey(s);
    const date = nightOf(s);
    s.performers.forEach((name, i) => {
      const pid = s.pids?.[i] ?? null;
      const key = pid ?? `n:${fold(name)}`;
      const p = m.get(key);
      if (!p) m.set(key, { key, name, pid, times: 1, last: date, lastKey: k });
      else {
        p.times++;
        if (k > p.lastKey) Object.assign(p, { last: date, lastKey: k, name: pid ? p.name : name });
      }
    });
  }
  return [...m.values()].sort((a, b) => (a.lastKey < b.lastKey ? 1 : a.lastKey > b.lastKey ? -1 : a.name.localeCompare(b.name)));
}

