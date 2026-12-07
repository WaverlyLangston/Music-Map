import { describe, expect, it } from 'vitest';
import { duePrompts, isPromptDue, promptQuestion } from './prompt';
import { nyWallToInstant } from './time';
import type { SaveRow } from '../state/saves';

const at = (wall: string) => nyWallToInstant(wall.slice(0, 10), wall.slice(11, 16));
const row = (id: string, startAt: string | null, date: string, p: Partial<SaveRow> = {}): SaveRow => ({
  event_id: id,
  starred_at: '2026-12-10T00:00:00.000Z',
  attended: null,
  attended_set_at: null,
  prompt_state: 'pending',
  snapshot: { venue: 'Union Pool', venue_id: 'v', event_name: null, performers: ['Big Band', 'Opener'], startAt, date },
  ...p,
});
const ctx = (wall: string, shown: string[] = [], laterOn: Record<string, string> = {}) => ({ at: at(wall), shown, laterOn });

describe('"Did you go?" prompts', () => {
  const r = row('e1', '2026-12-12T20:00', '2026-12-12');

  it('waits until 06:00 the day after the night', () => {
    expect(isPromptDue(r, ctx('2026-12-13T05:59'))).toBe(false);
    expect(isPromptDue(r, ctx('2026-12-13T06:00'))).toBe(true);
  });

  it('after-midnight shows belong to the previous night', () => {
    const late = row('e2', '2026-12-13T01:00', '2026-12-12');
    expect(isPromptDue(late, ctx('2026-12-13T10:00'))).toBe(true);
    expect(isPromptDue(late, ctx('2026-12-13T05:00'))).toBe(false);
  });

  it('untimed events wait for the morning after their listing date', () => {
    const u = row('e3', null, '2026-12-12');
    expect(isPromptDue(u, ctx('2026-12-12T23:00'))).toBe(false);
    expect(isPromptDue(u, ctx('2026-12-13T06:00'))).toBe(true);
  });

  it('skips unstarred, answered, asked and already-shown events', () => {
    const c = ctx('2026-12-13T10:00');
    expect(isPromptDue({ ...r, starred_at: null }, c)).toBe(false);
    expect(isPromptDue({ ...r, attended: false }, c)).toBe(false);
    expect(isPromptDue({ ...r, prompt_state: 'asked' }, c)).toBe(false);
    expect(isPromptDue(r, ctx('2026-12-13T10:00', ['e1']))).toBe(false);
  });

  it('"ask me later" re-asks on a later day only', () => {
    const l = { ...r, prompt_state: 'later' as const };
    expect(isPromptDue(l, ctx('2026-12-13T22:00', [], { e1: '2026-12-13' }))).toBe(false);
    expect(isPromptDue(l, ctx('2026-12-14T08:00', [], { e1: '2026-12-13' }))).toBe(true);
  });

  it('orders due prompts by show time', () => {
    const rows = {
      b: row('b', '2026-12-11T21:00', '2026-12-11'),
      a: row('a', '2026-12-10T19:00', '2026-12-10'),
      c: row('c', '2026-12-14T19:00', '2026-12-14'),
    };
    expect(duePrompts(rows, ctx('2026-12-13T10:00')).map((x) => x.event_id)).toEqual(['a', 'b']);
  });

  it('asks with the event name or performers', () => {
    expect(promptQuestion(r)).toBe('Did you go to Big Band & Opener at Union Pool?');
    expect(promptQuestion({ ...r, snapshot: { ...r.snapshot, event_name: 'Holiday Bash' } })).toBe('Did you go to Holiday Bash at Union Pool?');
  });
});
