/**
 * Saves: stars, attended marks and "Did you go?" state, one row per event.
 *
 * Guest mode keeps the rows in localStorage — durable device data, unlike the per-session page state. The row shape
 * matches the Supabase table `user_events(user_id, event_id, starred_at, attended, attended_set_at, prompt_state,
 * snapshot)` that the accounts milestone syncs; `merge()` combines device rows with account rows on sign-in.
 *
 * Rules:
 * - Star: creates the row (or re-stars it) with a snapshot so history survives the event leaving the dataset.
 * - Unstar: deletes the row unless `attended` is set (attended history is kept; `starred_at` becomes null).
 * - Attended can be set only once the event has started (time.ts `hasStarted`, honours `?now=`).
 * - prompt_state: 'pending' when starred (a prompt will be due after the night), 'asked' after Yes/No or once
 *   attended is set by hand, 'later' after "Ask me later".
 *
 * The pure functions take and return a new rows object; the `saves` signal + actions below wrap them for the UI.
 */
import { signal, type Signal } from '@preact/signals';
import { hasStarted, now, todayDate } from '../logic/time';

export type PromptState = 'pending' | 'asked' | 'later' | null;

export interface Snapshot {
  venue: string;
  venue_id: string;
  event_name: string | null;
  performers: string[];
  /** Trusted performer ids, same length as performers (extra, optional; used for "Performers seen" link cards). */
  pids?: (string | null)[];
  startAt: string | null; // 'YYYY-MM-DDTHH:MM' New York wall time
  date: string; // listing date 'YYYY-MM-DD'
}

export interface SaveRow {
  event_id: string;
  starred_at: string | null; // ISO instant; null = not starred (row kept for attended history)
  attended: boolean | null;
  attended_set_at: string | null; // ISO instant
  prompt_state: PromptState;
  snapshot: Snapshot;
}

export type SaveRows = Record<string, SaveRow>;

const iso = (at: Date) => at.toISOString();

// ---------------------------------------------------------------------------------------------------------------
// Pure functions

export function star(rows: SaveRows, eventId: string, snapshot: Snapshot, at: Date = now()): SaveRows {
  const prev = rows[eventId];
  return {
    ...rows,
    [eventId]: {
      event_id: eventId,
      starred_at: iso(at),
      attended: prev?.attended ?? null,
      attended_set_at: prev?.attended_set_at ?? null,
      prompt_state: prev?.prompt_state ?? 'pending',
      snapshot,
    },
  };
}

/** Unstar: the row is dropped unless attended is set, in which case only the star goes. */
export function unstar(rows: SaveRows, eventId: string): SaveRows {
  const prev = rows[eventId];
  if (!prev) return rows;
  const next = { ...rows };
  if (prev.attended === null) delete next[eventId];
  else next[eventId] = { ...prev, starred_at: null };
  return next;
}

/** Can the attended mark be set yet? Only once the event has started. */
export function canSetAttended(snapshot: Pick<Snapshot, 'date' | 'startAt'>, at: Date = now()): boolean {
  return hasStarted({ date: snapshot.date, startAt: snapshot.startAt }, at);
}

/**
 * Set (or clear with null) the attended mark. Returns the rows unchanged when the event has not started yet or the
 * event has no row. Setting it answers the "Did you go?" prompt too.
 */
export function setAttended(rows: SaveRows, eventId: string, attended: boolean | null, at: Date = now()): SaveRows {
  const prev = rows[eventId];
  if (!prev || !canSetAttended(prev.snapshot, at)) return rows;
  if (attended === null && prev.starred_at === null) {
    const next = { ...rows };
    delete next[eventId];
    return next;
  }
  return {
    ...rows,
    [eventId]: {
      ...prev,
      attended,
      attended_set_at: attended === null ? null : iso(at),
      prompt_state: attended === null ? prev.prompt_state : 'asked',
    },
  };
}

export function setPromptState(rows: SaveRows, eventId: string, state: PromptState): SaveRows {
  const prev = rows[eventId];
  if (!prev) return rows;
  return { ...rows, [eventId]: { ...prev, prompt_state: state } };
}

const PROMPT_RANK: Record<string, number> = { asked: 3, later: 2, pending: 1, null: 0 };

/** The later of two ISO instants (null-safe). */
function later(a: string | null, b: string | null): string | null {
  if (!a) return b;
  if (!b) return a;
  return a >= b ? a : b;
}

/**
 * Merge device rows into account rows (sign-in). Per event, per field:
 * - starred_at: the latest non-null timestamp (a star on either side survives — a union of stars);
 * - attended: the value with the later attended_set_at; a set value (true/false) beats null; on a tie true wins;
 * - prompt_state: 'asked' > 'later' > 'pending' > null, and 'asked' whenever attended ends up set;
 * - snapshot: the device's when both exist (fresher from the current dataset), otherwise whichever exists.
 */
export function merge(device: SaveRows, account: SaveRows): SaveRows {
  const out: SaveRows = {};
  const ids = new Set([...Object.keys(device), ...Object.keys(account)]);
  for (const id of ids) {
    const d = device[id];
    const a = account[id];
    if (!d || !a) {
      out[id] = { ...(d ?? a)! };
      continue;
    }
    let attended: boolean | null;
    let attendedAt: string | null;
    if (d.attended === null || a.attended === null) {
      const set = d.attended !== null ? d : a;
      attended = set.attended;
      attendedAt = set.attended_set_at;
    } else {
      const dt = d.attended_set_at ?? '';
      const at = a.attended_set_at ?? '';
      if (dt === at) {
        attended = d.attended || a.attended;
        attendedAt = d.attended_set_at;
      } else {
        const win = dt > at ? d : a;
        attended = win.attended;
        attendedAt = win.attended_set_at;
      }
    }
    let prompt: PromptState =
      PROMPT_RANK[String(d.prompt_state)] >= PROMPT_RANK[String(a.prompt_state)] ? d.prompt_state : a.prompt_state;
    if (attended !== null) prompt = 'asked';
    out[id] = {
      event_id: id,
      starred_at: later(d.starred_at, a.starred_at),
      attended,
      attended_set_at: attendedAt,
      prompt_state: prompt,
      snapshot: d.snapshot ?? a.snapshot,
    };
  }
  return out;
}

// ---------------------------------------------------------------------------------------------------------------
// Persistence + live store

export const SAVES_KEY = 'tunedin.saves.v1';
/** Device-only prompt bookkeeping: the calendar day each event was put off with "Ask me later". */
export const PROMPT_KEY = 'tunedin.prompt.v1';

function local(): Storage | null {
  try {
    return typeof localStorage !== 'undefined' ? localStorage : null;
  } catch {
    return null;
  }
}

export function readSaves(store: Storage | null = local()): SaveRows {
  try {
    const raw = store?.getItem(SAVES_KEY);
    if (!raw) return {};
    const p = JSON.parse(raw) as { v?: number; rows?: SaveRows };
    if (p.v !== 1 || !p.rows || typeof p.rows !== 'object') return {};
    const out: SaveRows = {};
    for (const [id, r] of Object.entries(p.rows)) if (r && r.snapshot && r.event_id === id) out[id] = r;
    return out;
  } catch {
    return {};
  }
}

export function writeSaves(rows: SaveRows, store: Storage | null = local()): void {
  try {
    store?.setItem(SAVES_KEY, JSON.stringify({ v: 1, rows }));
  } catch {
    /* quota / disabled: saves still work in memory for this run */
  }
}

/** All saved rows by event id. Replace the value (never mutate it). Persisted on every change. */
export const saves: Signal<SaveRows> = signal(readSaves());

let writing = false;
saves.subscribe((rows) => {
  if (writing) return;
  writeSaves(rows);
});
// Another tab changed the saves: follow it.
if (typeof addEventListener !== 'undefined') {
  addEventListener('storage', (e: StorageEvent) => {
    if (e.key !== SAVES_KEY) return;
    writing = true;
    saves.value = readSaves();
    writing = false;
  });
}

export interface PromptBook {
  laterOn: Record<string, string>; // event id -> 'YYYY-MM-DD' of the "Ask me later"
}

export function readPromptBook(store: Storage | null = local()): PromptBook {
  try {
    const p = JSON.parse(store?.getItem(PROMPT_KEY) ?? 'null') as PromptBook | null;
    return { laterOn: { ...(p?.laterOn ?? {}) } };
  } catch {
    return { laterOn: {} };
  }
}

function writePromptBook(b: PromptBook, store: Storage | null = local()): void {
  try {
    store?.setItem(PROMPT_KEY, JSON.stringify(b));
  } catch {
    /* ignore */
  }
}

// ---------------------------------------------------------------------------------------------------------------
// Actions for the UI

export function isStarred(eventId: string, rows: SaveRows = saves.value): boolean {
  return !!rows[eventId]?.starred_at;
}

export function starEvent(eventId: string, snapshot: Snapshot): void {
  saves.value = star(saves.value, eventId, snapshot);
}

export function unstarEvent(eventId: string): void {
  saves.value = unstar(saves.value, eventId);
}

export function toggleStar(eventId: string, snapshot: Snapshot, on: boolean): void {
  if (on) starEvent(eventId, snapshot);
  else unstarEvent(eventId);
}

/** Returns false (and changes nothing) when the event has not started yet. */
export function markAttended(eventId: string, attended: boolean | null): boolean {
  const next = setAttended(saves.value, eventId, attended);
  if (next === saves.value) return false;
  saves.value = next;
  return true;
}

/** Answer a "Did you go?" prompt. */
export function answerPrompt(eventId: string, answer: 'yes' | 'no' | 'later'): void {
  if (answer === 'later') {
    saves.value = setPromptState(saves.value, eventId, 'later');
    const b = readPromptBook();
    b.laterOn[eventId] = todayDate();
    writePromptBook(b);
    return;
  }
  const next = setAttended(saves.value, eventId, answer === 'yes');
  saves.value = setPromptState(next, eventId, 'asked');
}

/** Replace all rows (accounts milestone: after merge with the account's rows). */
export function replaceSaves(rows: SaveRows): void {
  saves.value = rows;
}
