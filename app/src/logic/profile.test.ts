import { describe, expect, it } from 'vitest';
import { attendedRows, performersSeen, upcomingRows } from './profile';
import { nyWallToInstant } from './time';
import type { SaveRow } from '../state/saves';

const at = (wall: string) => nyWallToInstant(wall.slice(0, 10), wall.slice(11, 16));
const row = (id: string, startAt: string, performers: string[], p: Partial<SaveRow> = {}, pids?: (string | null)[]): SaveRow => ({
  event_id: id,
  starred_at: '2026-12-01T00:00:00.000Z',
  attended: null,
  attended_set_at: null,
  prompt_state: 'pending',
  snapshot: { venue: 'V', venue_id: 'v', event_name: null, performers, pids, startAt, date: startAt.slice(0, 10) },
  ...p,
});

describe('profile lists', () => {
  const rows = {
    a: row('a', '2026-12-10T20:00', ['Alpha', 'Beta'], { attended: true }, ['pf_a', null]),
    b: row('b', '2026-12-11T20:00', ['ALPHA', 'Béta'], { attended: true, starred_at: null }, ['pf_a', null]),
    c: row('c', '2026-12-12T20:00', ['Gamma'], { attended: false }),
    d: row('d', '2026-12-14T20:00', ['Delta']),
    e: row('e', '2026-12-13T21:00', ['Eps']),
  };
  const now = at('2026-12-12T22:00');

  it('upcoming = starred future, soonest first', () => {
    expect(upcomingRows(rows, now).map((r) => r.event_id)).toEqual(['e', 'd']);
  });

  it('recent shows = attended past, most recent first (unstarred kept)', () => {
    expect(attendedRows(rows, now).map((r) => r.event_id)).toEqual(['b', 'a']);
  });

  it('performers seen: by trusted id, else folded name; times and last seen', () => {
    const seen = performersSeen(attendedRows(rows, now));
    expect(seen.map((p) => [p.key, p.times, p.last])).toEqual([
      ['pf_a', 2, '2026-12-11'],
      ['n:beta', 2, '2026-12-11'],
    ]);
    expect(seen[1].name).toBe('Béta');
  });
});
