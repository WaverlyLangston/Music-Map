import { describe, it, expect, beforeEach, vi, afterEach } from 'vitest';
import { SyncEngine, reconcile, changedIds, toDb, fromDb, SYNC_QUEUE_KEY, SYNC_STATE_KEY, type DbClient, type DbRow, type SyncDeps } from './sync';
import { star, unstar, type SaveRows, type Snapshot } from './saves';

class MemStore implements Storage {
  m = new Map<string, string>();
  get length() {
    return this.m.size;
  }
  clear() {
    this.m.clear();
  }
  getItem(k: string) {
    return this.m.get(k) ?? null;
  }
  key(i: number) {
    return [...this.m.keys()][i] ?? null;
  }
  removeItem(k: string) {
    this.m.delete(k);
  }
  setItem(k: string, v: string) {
    this.m.set(k, v);
  }
}

/** Fake supabase-js: a table of rows for several users, RLS-like filtering by the signed-in uid, request log. */
class FakeDb implements DbClient {
  table = new Map<string, DbRow>(); // `${user_id}|${event_id}`
  log: { op: 'select' | 'upsert' | 'delete'; rows?: DbRow[]; ids?: string[]; uid?: string }[] = [];
  fail = 0; // fail the next n requests
  constructor(public authUid: string) {}
  private res<T>(data: T) {
    if (this.fail > 0) {
      this.fail--;
      return Promise.resolve({ data: null, error: { message: 'network down' } });
    }
    return Promise.resolve({ data, error: null });
  }
  seed(r: DbRow) {
    this.table.set(`${r.user_id}|${r.event_id}`, r);
  }
  rowsOf(uid: string) {
    return [...this.table.values()].filter((r) => r.user_id === uid);
  }
  from(_t: string) {
    return {
      select: (_c: string) => ({
        eq: (_col: string, uid: string) => {
          this.log.push({ op: 'select', uid });
          return this.res(this.rowsOf(this.authUid).filter((r) => r.user_id === uid));
        },
      }),
      upsert: (rows: DbRow[], _o: { onConflict: string }) => {
        this.log.push({ op: 'upsert', rows });
        // Applied only on success; RLS-like: rows for another user are ignored.
        return this.res(null).then((x) => {
          if (!x.error) for (const row of rows) if (row.user_id === this.authUid) this.seed({ ...row, updated_at: 'now' });
          return x;
        });
      },
      delete: () => ({
        eq: (_c: string, uid: string) => ({
          in: (_c2: string, ids: string[]) => {
            this.log.push({ op: 'delete', ids, uid });
            return this.res(null).then((x) => {
              if (!x.error && uid === this.authUid) for (const id of ids) this.table.delete(`${uid}|${id}`);
              return x;
            });
          },
        }),
      }),
    };
  }
}

const snap = (id: string): Snapshot => ({ venue: `V ${id}`, venue_id: `v_${id}`, event_name: `Show ${id}`, performers: ['A'], startAt: '2026-12-12T20:00', date: '2026-12-12' });
const T1 = new Date('2026-12-01T12:00:00Z');
const T2 = new Date('2026-12-02T12:00:00Z');

/** A tiny signal-like store for the device rows. */
function deviceStore(initial: SaveRows) {
  let rows = initial;
  const subs = new Set<(p: SaveRows, n: SaveRows) => void>();
  return {
    get: () => rows,
    set: (n: SaveRows) => {
      const p = rows;
      rows = n;
      for (const s of subs) s(p, n);
    },
    subscribe: (cb: (p: SaveRows, n: SaveRows) => void) => {
      subs.add(cb);
      return () => subs.delete(cb);
    },
  };
}

function engineFor(db: FakeDb, dev: ReturnType<typeof deviceStore>, store: Storage, extra: Partial<SyncDeps> = {}) {
  return new SyncEngine({
    db,
    uid: db.authUid,
    store,
    getRows: dev.get,
    setRows: dev.set,
    subscribe: dev.subscribe,
    debounceMs: 50,
    backoff: [100, 200],
    ...extra,
  });
}

const flushTimers = async (ms: number) => {
  await vi.advanceTimersByTimeAsync(ms);
};

describe('row mapping', () => {
  it('round-trips and normalises Postgres timestamps', () => {
    const rows = star({}, 'e1', snap('e1'), T1);
    const db = toDb('u1', rows.e1);
    expect(db.user_id).toBe('u1');
    const back = fromDb({ ...db, starred_at: '2026-12-01T12:00:00+00:00' });
    expect(back).toEqual(rows.e1);
  });
  it('changedIds finds added, removed and changed rows', () => {
    const a = star(star({}, 'e1', snap('e1'), T1), 'e2', snap('e2'), T1);
    const b = star(unstar(a, 'e1'), 'e3', snap('e3'), T1);
    expect(changedIds(a, b).sort()).toEqual(['e1', 'e3']);
    expect(changedIds(a, JSON.parse(JSON.stringify(a)))).toEqual([]);
  });
});

describe('reconcile', () => {
  const dev = star({}, 'e1', snap('e1'), T1);
  const acc = star({}, 'e2', snap('e2'), T1);
  it('first sign-in merges (union)', () => {
    expect(Object.keys(reconcile(dev, acc, true, new Set(), new Set())).sort()).toEqual(['e1', 'e2']);
  });
  it('later opens: account wins, synced-but-gone rows were deleted elsewhere, pending device rows win', () => {
    // e1 was synced before and is gone from the account → dropped
    expect(Object.keys(reconcile(dev, acc, false, new Set(['e1']), new Set()))).toEqual(['e2']);
    // ...unless it changed here and is pending
    expect(Object.keys(reconcile(dev, acc, false, new Set(['e1']), new Set(['e1']))).sort()).toEqual(['e1', 'e2']);
    // a pending delete of an account row
    expect(Object.keys(reconcile({}, acc, false, new Set(['e2']), new Set(['e2'])))).toEqual([]);
    // the account's version of a row wins when not pending
    const devStar = star({}, 'e2', snap('e2'), T2);
    expect(reconcile(devStar, acc, false, new Set(['e2']), new Set()).e2.starred_at).toBe(T1.toISOString());
  });
});

describe('SyncEngine', () => {
  let store: MemStore;
  beforeEach(() => {
    vi.useFakeTimers();
    store = new MemStore();
  });
  afterEach(() => vi.useRealTimers());

  it('merge on sign-in: device 2 + account 1 → all 3 on both sides; only changed rows upserted, all with the uid', async () => {
    const db = new FakeDb('u1');
    db.seed(toDb('u1', star({}, 'acc1', snap('acc1'), T1).acc1));
    db.seed(toDb('u2', star({}, 'other', snap('other'), T1).other)); // another user's row: invisible
    const dev = deviceStore(star(star({}, 'd1', snap('d1'), T2), 'd2', snap('d2'), T2));
    const eng = engineFor(db, dev, store);
    expect(await eng.start()).toBe(true);
    expect(Object.keys(dev.get()).sort()).toEqual(['acc1', 'd1', 'd2']);
    expect(db.rowsOf('u1').map((r) => r.event_id).sort()).toEqual(['acc1', 'd1', 'd2']);
    const ups = db.log.filter((l) => l.op === 'upsert');
    expect(ups).toHaveLength(1);
    expect(ups[0].rows!.map((r) => r.event_id).sort()).toEqual(['d1', 'd2']); // acc1 unchanged → not sent
    expect(ups[0].rows!.every((r) => r.user_id === 'u1')).toBe(true);
    expect(db.rowsOf('u2')).toHaveLength(1);
    expect(JSON.parse(store.getItem(SYNC_STATE_KEY)!)).toEqual({ uid: 'u1', synced: ['acc1', 'd1', 'd2'] });
    eng.stop();
  });

  it('queues every change, debounces, upserts and deletes', async () => {
    const db = new FakeDb('u1');
    const dev = deviceStore({});
    const eng = engineFor(db, dev, store);
    await eng.start();
    dev.set(star(dev.get(), 'e1', snap('e1'), T1));
    dev.set(star(dev.get(), 'e2', snap('e2'), T1));
    expect(eng.pending().sort()).toEqual(['e1', 'e2']);
    expect(db.log.filter((l) => l.op === 'upsert')).toHaveLength(0); // debounced
    await flushTimers(60);
    expect(db.log.filter((l) => l.op === 'upsert')).toHaveLength(1);
    expect(db.rowsOf('u1')).toHaveLength(2);
    expect(eng.pending()).toEqual([]);
    dev.set(unstar(dev.get(), 'e1'));
    await flushTimers(60);
    expect(db.log.at(-1)).toMatchObject({ op: 'delete', ids: ['e1'], uid: 'u1' });
    expect(db.rowsOf('u1').map((r) => r.event_id)).toEqual(['e2']);
    eng.stop();
  });

  it('keeps the queue in storage across failures and retries (backoff + online event)', async () => {
    const db = new FakeDb('u1');
    const dev = deviceStore({});
    const errors: string[] = [];
    const events = new EventTarget();
    let online = true;
    const eng = engineFor(db, dev, store, { onError: (k) => errors.push(k), events, isOnline: () => online });
    await eng.start();
    db.fail = 2;
    dev.set(star(dev.get(), 'e1', snap('e1'), T1));
    await flushTimers(60); // first try fails
    expect(errors).toEqual(['push']);
    expect(JSON.parse(store.getItem(SYNC_QUEUE_KEY)!)).toEqual({ uid: 'u1', ids: ['e1'] });
    await flushTimers(100); // retry 1 fails (reported once only)
    expect(errors).toEqual(['push']);
    online = false;
    await flushTimers(200); // retry 2 succeeds
    expect(db.rowsOf('u1')).toHaveLength(1);
    expect(store.getItem(SYNC_QUEUE_KEY)).toBeNull();
    // offline failure → waits; 'online' retries immediately
    db.fail = 1;
    dev.set(star(dev.get(), 'e2', snap('e2'), T1));
    await flushTimers(60);
    expect(db.rowsOf('u1')).toHaveLength(1);
    online = true;
    events.dispatchEvent(new Event('online'));
    await flushTimers(1);
    expect(db.rowsOf('u1')).toHaveLength(2);
    eng.stop();
  });

  it('a queue left by a reload is pushed on the next start; changes during the fetch win', async () => {
    const db = new FakeDb('u1');
    db.seed(toDb('u1', star({}, 'a', snap('a'), T1).a));
    const dev = deviceStore({});
    const e1 = engineFor(db, dev, store);
    await e1.start(); // device now has 'a'
    e1.stop();
    // offline edits before a reload: unstar 'a', star 'b' (queued only)
    store.setItem(SYNC_QUEUE_KEY, JSON.stringify({ uid: 'u1', ids: ['a', 'b'] }));
    dev.set(star(unstar(dev.get(), 'a'), 'b', snap('b'), T2));
    const e2 = engineFor(db, dev, store);
    await e2.start();
    expect(Object.keys(dev.get())).toEqual(['b']);
    expect(db.rowsOf('u1').map((r) => r.event_id)).toEqual(['b']);
    expect(e2.pending()).toEqual([]);
    e2.stop();
  });

  it('start fails offline → retries later and then merges', async () => {
    const db = new FakeDb('u1');
    db.fail = 1;
    const dev = deviceStore(star({}, 'd', snap('d'), T1));
    const errors: string[] = [];
    const eng = engineFor(db, dev, store, { onError: (k) => errors.push(k) });
    expect(await eng.start()).toBe(false);
    expect(errors).toEqual(['start']);
    dev.set(star(dev.get(), 'e', snap('e'), T1)); // queued while not started
    await flushTimers(150);
    expect(db.rowsOf('u1').map((r) => r.event_id).sort()).toEqual(['d', 'e']);
    eng.stop();
  });

  it('ignores a queue that belongs to another user', async () => {
    store.setItem(SYNC_QUEUE_KEY, JSON.stringify({ uid: 'someone-else', ids: ['x'] }));
    const db = new FakeDb('u1');
    const eng = engineFor(db, deviceStore({}), store);
    expect(eng.pending()).toEqual([]);
    await eng.start();
    expect(db.log.filter((l) => l.op !== 'select')).toEqual([]);
    eng.stop();
  });
});
