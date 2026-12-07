import { describe, expect, it } from 'vitest';
import { canSetAttended, merge, readSaves, setAttended, setPromptState, star, unstar, writeSaves, type SaveRow, type SaveRows, type Snapshot } from './saves';
import { nyWallToInstant } from '../logic/time';

class MemStorage {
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

const snap = (startAt: string | null, date = '2026-12-12'): Snapshot => ({
  venue: 'Bowery Ballroom',
  venue_id: 'v_1',
  event_name: null,
  performers: ['A', 'B'],
  startAt,
  date,
});
const at = (wall: string) => nyWallToInstant(wall.slice(0, 10), wall.slice(11, 16));

describe('saves: star / unstar', () => {
  it('star creates a pending row with a snapshot', () => {
    const r = star({}, 'e1', snap('2026-12-12T20:00'), at('2026-12-12T19:00'));
    expect(r.e1.starred_at).toBe(at('2026-12-12T19:00').toISOString());
    expect(r.e1.attended).toBeNull();
    expect(r.e1.prompt_state).toBe('pending');
    expect(r.e1.snapshot.venue).toBe('Bowery Ballroom');
  });

  it('unstar drops the row when attended is not set', () => {
    const r = unstar(star({}, 'e1', snap('2026-12-12T20:00')), 'e1');
    expect(r).toEqual({});
  });

  it('unstar keeps the row (without the star) when attended is set', () => {
    let r = star({}, 'e1', snap('2026-12-12T20:00'), at('2026-12-12T19:00'));
    r = setAttended(r, 'e1', true, at('2026-12-12T21:00'));
    r = unstar(r, 'e1');
    expect(r.e1.starred_at).toBeNull();
    expect(r.e1.attended).toBe(true);
  });

  it('re-starring keeps attended and prompt state', () => {
    let r = star({}, 'e1', snap('2026-12-12T20:00'), at('2026-12-12T19:00'));
    r = setAttended(r, 'e1', false, at('2026-12-12T21:00'));
    r = star(unstar(r, 'e1'), 'e1', snap('2026-12-12T20:00'), at('2026-12-12T22:00'));
    expect(r.e1.attended).toBe(false);
    expect(r.e1.prompt_state).toBe('asked');
  });
});

describe('saves: attended', () => {
  it('cannot be set before the event starts', () => {
    const r = star({}, 'e1', snap('2026-12-12T20:00'), at('2026-12-12T19:00'));
    expect(canSetAttended(r.e1.snapshot, at('2026-12-12T19:59'))).toBe(false);
    expect(setAttended(r, 'e1', true, at('2026-12-12T19:59'))).toBe(r);
  });

  it('can be set from the start minute; answers the prompt', () => {
    const r = setAttended(star({}, 'e1', snap('2026-12-12T20:00')), 'e1', true, at('2026-12-12T20:00'));
    expect(r.e1.attended).toBe(true);
    expect(r.e1.attended_set_at).toBe(at('2026-12-12T20:00').toISOString());
    expect(r.e1.prompt_state).toBe('asked');
  });

  it('untimed events can be marked once their listing date begins', () => {
    const r = star({}, 'e1', snap(null, '2026-12-12'));
    expect(setAttended(r, 'e1', true, at('2026-12-11T23:00')).e1.attended).toBeNull();
    expect(setAttended(r, 'e1', true, at('2026-12-12T00:01')).e1.attended).toBe(true);
  });

  it('clearing attended on an unstarred row removes it', () => {
    let r = setAttended(star({}, 'e1', snap('2026-12-12T20:00')), 'e1', true, at('2026-12-12T21:00'));
    r = unstar(r, 'e1');
    expect(setAttended(r, 'e1', null, at('2026-12-12T22:00'))).toEqual({});
  });

  it('ignores unknown events', () => {
    expect(setAttended({}, 'nope', true, at('2026-12-12T22:00'))).toEqual({});
    expect(setPromptState({}, 'nope', 'later')).toEqual({});
  });
});

describe('saves: merge', () => {
  const row = (p: Partial<SaveRow>): SaveRow => ({
    event_id: 'e1',
    starred_at: '2026-12-01T10:00:00.000Z',
    attended: null,
    attended_set_at: null,
    prompt_state: 'pending',
    snapshot: snap('2026-12-12T20:00'),
    ...p,
  });

  it('keeps rows that exist on one side only', () => {
    const d: SaveRows = { e1: row({}) };
    const a: SaveRows = { e2: row({ event_id: 'e2' }) };
    expect(Object.keys(merge(d, a)).sort()).toEqual(['e1', 'e2']);
  });

  it('latest starred_at wins; a star on either side survives', () => {
    const m = merge({ e1: row({ starred_at: '2026-12-02T00:00:00.000Z' }) }, { e1: row({}) });
    expect(m.e1.starred_at).toBe('2026-12-02T00:00:00.000Z');
    const n = merge({ e1: row({ starred_at: null, attended: true, attended_set_at: '2026-12-13T00:00:00.000Z' }) }, { e1: row({}) });
    expect(n.e1.starred_at).toBe('2026-12-01T10:00:00.000Z');
  });

  it('attended true beats null; later attended_set_at wins between set values', () => {
    const m = merge({ e1: row({}) }, { e1: row({ attended: true, attended_set_at: '2026-12-13T01:00:00.000Z', prompt_state: 'asked' }) });
    expect(m.e1.attended).toBe(true);
    expect(m.e1.prompt_state).toBe('asked');
    const n = merge(
      { e1: row({ attended: false, attended_set_at: '2026-12-14T00:00:00.000Z' }) },
      { e1: row({ attended: true, attended_set_at: '2026-12-13T00:00:00.000Z' }) },
    );
    expect(n.e1.attended).toBe(false);
    expect(n.e1.attended_set_at).toBe('2026-12-14T00:00:00.000Z');
  });

  it('prompt_state takes the most advanced; snapshots are kept', () => {
    const m = merge({ e1: row({ prompt_state: 'later' }) }, { e1: row({ prompt_state: 'pending', snapshot: snap(null) }) });
    expect(m.e1.prompt_state).toBe('later');
    expect(m.e1.snapshot.startAt).toBe('2026-12-12T20:00');
  });
});

describe('saves: storage', () => {
  it('round-trips and ignores malformed data', () => {
    const s = new MemStorage() as Storage;
    const r = star({}, 'e1', snap('2026-12-12T20:00'));
    writeSaves(r, s);
    expect(readSaves(s)).toEqual(r);
    s.setItem('tunedin.saves.v1', '{nope');
    expect(readSaves(s)).toEqual({});
  });
});
