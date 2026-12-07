/**
 * Account sync engine: keeps the device's saves (saves.ts) and the account's `user_events` rows in step.
 *
 * Kept free of Supabase imports so it can be tested with a fake client: `DbClient` is the small slice of the
 * supabase-js query builder it uses (select / upsert / delete on `user_events`).
 *
 * start():
 * - First sign-in of this user on this device (no sync record for the uid): `merge(device, account)` — device data
 *   joins the account. The merged rows replace the device rows; rows that differ from the account are upserted.
 * - Later app opens with the same signed-in user: the account is the source of truth, except rows changed on this
 *   device and not yet pushed (still in the queue), which win. Rows that were synced before and are gone from the
 *   account were deleted on another device, so they go here too (no resurrection).
 * Then every saves change queues its event id; the queue (localStorage, per uid) is flushed debounced: a row that
 * exists is upserted, a row that is gone is deleted. Failures retry with backoff and when the browser comes back
 * online; the queue survives reloads.
 */
import { merge, type SaveRow, type SaveRows, type PromptState, type Snapshot } from './saves';

export const USER_EVENTS = 'user_events';
export const SYNC_STATE_KEY = 'tunedin.account.v1';
export const SYNC_QUEUE_KEY = 'tunedin.syncq.v1';

export interface DbRow {
  user_id: string;
  event_id: string;
  starred_at: string | null;
  attended: boolean | null;
  attended_set_at: string | null;
  prompt_state: PromptState;
  snapshot: Snapshot | null;
  updated_at?: string;
}

export interface DbError {
  message: string;
}
type Res<T> = PromiseLike<{ data: T | null; error: DbError | null }>;

/** The slice of a supabase-js client this engine uses. */
export interface DbClient {
  from(table: string): {
    select(columns: string): { eq(column: string, value: string): Res<DbRow[]> };
    upsert(rows: DbRow[], options: { onConflict: string }): Res<unknown>;
    delete(): { eq(column: string, value: string): { in(column: string, values: string[]): Res<unknown> } };
  };
}

export function toDb(uid: string, r: SaveRow): DbRow {
  return {
    user_id: uid,
    event_id: r.event_id,
    starred_at: r.starred_at,
    attended: r.attended,
    attended_set_at: r.attended_set_at,
    prompt_state: r.prompt_state,
    snapshot: r.snapshot,
  };
}

/** Postgres returns timestamptz as '2026-12-12T19:00:00+00:00'; the device keeps toISOString() form. */
function isoOrNull(s: string | null | undefined): string | null {
  if (!s) return null;
  const t = Date.parse(s);
  return Number.isNaN(t) ? s : new Date(t).toISOString();
}

export function fromDb(d: DbRow): SaveRow | null {
  if (!d || typeof d.event_id !== 'string' || !d.snapshot) return null;
  return {
    event_id: d.event_id,
    starred_at: isoOrNull(d.starred_at),
    attended: d.attended ?? null,
    attended_set_at: isoOrNull(d.attended_set_at),
    prompt_state: d.prompt_state ?? null,
    snapshot: d.snapshot,
  };
}

const key = (r: SaveRow | undefined) =>
  r ? JSON.stringify([r.starred_at, r.attended, r.attended_set_at, r.prompt_state, r.snapshot]) : '';

export function sameRow(a: SaveRow | undefined, b: SaveRow | undefined): boolean {
  return key(a) === key(b);
}

/** Event ids whose row differs between two rows objects (added, removed or changed). */
export function changedIds(prev: SaveRows, next: SaveRows): string[] {
  const out: string[] = [];
  for (const id of new Set([...Object.keys(prev), ...Object.keys(next)])) {
    if (prev[id] !== next[id] && !sameRow(prev[id], next[id])) out.push(id);
  }
  return out;
}

interface SyncRecord {
  uid: string;
  synced: string[];
}
interface QueueRecord {
  uid: string;
  ids: string[];
}

function readJson<T>(store: Storage | null, k: string): T | null {
  try {
    return JSON.parse(store?.getItem(k) ?? 'null') as T | null;
  } catch {
    return null;
  }
}
function writeJson(store: Storage | null, k: string, v: unknown): void {
  try {
    if (v === null) store?.removeItem(k);
    else store?.setItem(k, JSON.stringify(v));
  } catch {
    /* storage full / disabled: sync still works for this run */
  }
}

/** Forget this device's sync bookkeeping (sign-out). The saves themselves stay. */
export function clearSyncRecords(store: Storage | null): void {
  writeJson(store, SYNC_STATE_KEY, null);
  writeJson(store, SYNC_QUEUE_KEY, null);
}

/**
 * Pure reconcile step of start(). Returns the rows the device should hold and the account should match.
 * `firstSignIn`: no sync record for this uid on this device. `pending`: ids changed here and not yet pushed.
 */
export function reconcile(device: SaveRows, account: SaveRows, firstSignIn: boolean, synced: Set<string>, pending: Set<string>): SaveRows {
  if (firstSignIn) return merge(device, account);
  const out: SaveRows = {};
  for (const id of new Set([...Object.keys(device), ...Object.keys(account)])) {
    const d = device[id];
    const a = account[id];
    if (pending.has(id)) {
      if (d) out[id] = d; // pushed below; an absent device row = a pending delete
    } else if (a) {
      // The account wins; keep the device's snapshot object when equal so references stay stable.
      out[id] = d && sameRow(d, a) ? d : a;
    } else if (d && !synced.has(id)) {
      out[id] = d; // never synced (e.g. queue lost): keep it and push it
    }
    // else: synced before, gone from the account → deleted on another device
  }
  return out;
}

export type SyncStatus = 'idle' | 'syncing' | 'offline' | 'error';

export interface SyncDeps {
  db: DbClient;
  uid: string;
  store: Storage | null;
  getRows(): SaveRows;
  setRows(rows: SaveRows): void;
  /** Subscribe to saves changes; returns an unsubscribe. */
  subscribe(cb: (prev: SaveRows, next: SaveRows) => void): () => void;
  onStatus?(s: SyncStatus): void;
  /** Called on a failure the user should hear about (once per failure streak). */
  onError?(kind: 'start' | 'push', err: unknown): void;
  debounceMs?: number;
  /** Retry delays in ms; the last repeats. */
  backoff?: number[];
  isOnline?(): boolean;
  /** Where 'online' events come from (window in the app). */
  events?: Pick<EventTarget, 'addEventListener' | 'removeEventListener'> | null;
}

export class SyncEngine {
  private d: SyncDeps;
  private unsub: (() => void) | null = null;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private tries = 0;
  private started = false;
  private stopped = false;
  private applying = false;
  private inflight: Promise<boolean> | null = null;
  private starting: Promise<boolean> | null = null;
  private reported = false;
  private onlineHandler = () => this.retryNow();

  constructor(deps: SyncDeps) {
    this.d = { debounceMs: 800, backoff: [2000, 5000, 15000, 30000, 60000], ...deps };
  }

  // ----- persistence of the queue and the sync record

  private queue(): string[] {
    const q = readJson<QueueRecord>(this.d.store, SYNC_QUEUE_KEY);
    return q && q.uid === this.d.uid && Array.isArray(q.ids) ? q.ids : [];
  }
  private setQueue(ids: string[]): void {
    writeJson(this.d.store, SYNC_QUEUE_KEY, ids.length ? { uid: this.d.uid, ids } : null);
  }
  private record(): SyncRecord | null {
    const r = readJson<SyncRecord>(this.d.store, SYNC_STATE_KEY);
    return r && r.uid === this.d.uid && Array.isArray(r.synced) ? r : null;
  }
  private setSynced(ids: Iterable<string>): void {
    writeJson(this.d.store, SYNC_STATE_KEY, { uid: this.d.uid, synced: [...ids].sort() });
  }
  /** Ids currently waiting to be pushed (for tests and the UI). */
  pending(): string[] {
    return this.queue();
  }

  private status(s: SyncStatus): void {
    this.d.onStatus?.(s);
  }

  // ----- lifecycle

  /** Start listening to changes, then reconcile with the account. Resolves true when the account was reached. */
  start(): Promise<boolean> {
    if (this.stopped) return Promise.resolve(false);
    if (!this.unsub) {
      // Listen first, so changes made while the account is being fetched are queued (and win in reconcile).
      this.unsub = this.d.subscribe((prev, next) => {
        if (this.applying || this.stopped) return;
        const ids = changedIds(prev, next);
        if (!ids.length) return;
        this.setQueue([...new Set([...this.queue(), ...ids])]);
        if (this.started) this.schedule(this.d.debounceMs!);
      });
      this.d.events?.addEventListener('online', this.onlineHandler);
    }
    if (!this.starting) {
      this.starting = this.doStart().finally(() => {
        this.starting = null;
      });
    }
    return this.starting;
  }

  private async doStart(): Promise<boolean> {
    const { db, uid } = this.d;
    this.status('syncing');
    try {
      const res = await db.from(USER_EVENTS).select('*').eq('user_id', uid);
      if (res.error) throw res.error;
      if (this.stopped) return false;
      const account: SaveRows = {};
      for (const d of res.data ?? []) {
        if (d.user_id !== uid) continue; // RLS already guarantees this; belt and braces
        const r = fromDb(d);
        if (r) account[r.event_id] = r;
      }
      const rec = this.record();
      const pending = new Set(this.queue());
      const device = this.d.getRows();
      const next = reconcile(device, account, !rec, new Set(rec?.synced ?? []), pending);

      if (changedIds(device, next).length) {
        this.applying = true;
        try {
          this.d.setRows(next);
        } finally {
          this.applying = false;
        }
      }
      const upserts = Object.values(next).filter((r) => !sameRow(r, account[r.event_id]));
      const deletes = Object.keys(account).filter((id) => !next[id]);
      await this.push(upserts, deletes);
      if (this.stopped) return false;
      // Everything is pushed; anything changed meanwhile is re-queued by the subscription.
      this.setQueue(this.queue().filter((id) => !pending.has(id) || !sameRow(this.d.getRows()[id], next[id])));
      this.setSynced(Object.keys(next));
      this.started = true;
      this.tries = 0;
      this.reported = false;
      this.status('idle');
      if (this.queue().length) this.schedule(this.d.debounceMs!);
      return true;
    } catch (err) {
      this.fail('start', err);
      return false;
    }
  }

  /** Stop syncing (sign-out). Pending changes stay in the queue only until clearSyncRecords(). */
  stop(): void {
    this.stopped = true;
    this.unsub?.();
    this.unsub = null;
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
    this.d.events?.removeEventListener('online', this.onlineHandler);
  }

  // ----- pushing

  private async push(upserts: SaveRow[], deletes: string[]): Promise<void> {
    const { db, uid } = this.d;
    if (upserts.length) {
      const r = await db.from(USER_EVENTS).upsert(
        upserts.map((row) => toDb(uid, row)),
        { onConflict: 'user_id,event_id' },
      );
      if (r.error) throw r.error;
    }
    if (deletes.length) {
      const r = await db.from(USER_EVENTS).delete().eq('user_id', uid).in('event_id', deletes);
      if (r.error) throw r.error;
    }
  }

  private schedule(ms: number): void {
    if (this.stopped) return;
    if (this.timer) clearTimeout(this.timer);
    this.timer = setTimeout(() => {
      this.timer = null;
      void (this.started ? this.flush() : this.start());
    }, ms);
  }

  private retryNow(): void {
    if (this.stopped) return;
    if (!this.started || this.queue().length) this.schedule(0);
  }

  private fail(kind: 'start' | 'push', err: unknown): void {
    if (this.stopped) return;
    const offline = this.d.isOnline ? !this.d.isOnline() : false;
    this.status(offline ? 'offline' : 'error');
    if (!this.reported) {
      this.reported = true;
      this.d.onError?.(kind, err);
    }
    const b = this.d.backoff!;
    const wait = b[Math.min(this.tries, b.length - 1)];
    this.tries++;
    // Offline: wait for the 'online' event, with a slow timer as a fallback.
    this.schedule(offline ? Math.max(wait, b[b.length - 1]) : wait);
  }

  /** Push the queued rows now. Resolves true when the queue is empty afterwards. */
  flush(): Promise<boolean> {
    if (this.stopped || !this.started) return Promise.resolve(false);
    if (this.inflight) return this.inflight.then(() => this.flush());
    this.inflight = this.doFlush().finally(() => {
      this.inflight = null;
    });
    return this.inflight;
  }

  private async doFlush(): Promise<boolean> {
    const ids = this.queue();
    if (!ids.length) return true;
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
    const rows = this.d.getRows();
    const upserts = ids.filter((id) => rows[id]).map((id) => rows[id]);
    const deletes = ids.filter((id) => !rows[id]);
    this.status('syncing');
    try {
      await this.push(upserts, deletes);
    } catch (err) {
      this.fail('push', err);
      return false;
    }
    // Drop what was sent, unless it changed again while in flight.
    const now = this.d.getRows();
    const left = this.queue().filter((id) => !ids.includes(id) || !sameRow(now[id], rows[id]));
    this.setQueue(left);
    const rec = new Set(this.record()?.synced ?? []);
    for (const id of ids) {
      if (rows[id]) rec.add(id);
      else rec.delete(id);
    }
    this.setSynced(rec);
    this.tries = 0;
    this.reported = false;
    this.status('idle');
    if (left.length) this.schedule(this.d.debounceMs!);
    return left.length === 0;
  }
}
